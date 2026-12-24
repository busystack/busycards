#!/usr/bin/env python3
"""Create the deterministic, hash-inventoried public dependency bundle."""

import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tarfile
import tempfile

from prepare_offline import bundle_paths, mirror_path, restore_inputs
from verify_shared_dependencies import copy_shared, git, resolved_shared


APP = Path(__file__).resolve().parents[1]
EPOCH = int(os.environ.get("SOURCE_DATE_EPOCH", "1790899200"))
SQLCIPHER_SHA256 = (
    "cd09126c9e85191f2b4f57e6c0bcd232c7481f56fb1d659b79374ccad21bfef9"
)


def regular_files(root: Path) -> list[Path]:
    if root.is_symlink() or not root.is_dir():
        raise ValueError(f"Dependency input directory is unavailable: {root}")
    result = []
    for directory, folders, files in os.walk(root, followlinks=False):
        folders.sort()
        files.sort()
        for name in folders:
            path = Path(directory) / name
            if path.is_symlink():
                raise ValueError(f"Dependency input symlink is forbidden: {path}")
        for name in files:
            path = Path(directory) / name
            info = path.stat(follow_symlinks=False)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise ValueError(f"Dependency input must be one regular file: {path}")
            result.append(path)
    return result


def add_directory(archive: tarfile.TarFile, name: str) -> None:
    item = tarfile.TarInfo(name)
    item.type = tarfile.DIRTYPE
    item.mode = 0o755
    item.mtime = EPOCH
    item.uid = item.gid = 0
    item.uname = item.gname = ""
    archive.addfile(item)


def add_file(archive: tarfile.TarFile, source: Path, name: str) -> None:
    item = archive.gettarinfo(str(source), name)
    if not item.isfile():
        raise ValueError(f"Dependency input must be a regular file: {source}")
    item.uid = item.gid = 0
    item.uname = item.gname = ""
    item.mtime = EPOCH
    item.mode = 0o755 if source.stat().st_mode & 0o111 else 0o644
    with source.open("rb") as stream:
        archive.addfile(item, stream)


def resolve(app, cache, flutter, *, offline=False):
    dart = flutter.parent / 'cache/dart-sdk/bin/dart'
    env = dict(os.environ, PUB_CACHE=str(cache), PUB_HOSTED_URL='https://pub.dev')
    resolution = ['pub', 'get', '--enforce-lockfile']
    if offline:
        resolution.append('--offline')
    lock_bytes = (app / 'pubspec.lock').read_bytes()
    subprocess.run([flutter, *resolution], cwd=app, env=env, check=True)
    if (app / 'pubspec.lock').read_bytes() != lock_bytes:
        raise ValueError('Locked application resolution changed pubspec.lock')
    records = resolved_shared(app, cache)
    with tempfile.TemporaryDirectory(prefix='busycards-offline-libraries-') as projects:
        for project in copy_shared(records, Path(projects)).values():
            subprocess.run([dart, *resolution], cwd=project, env=env, check=True)
    return records


def prepare_project(directory):
    directory.mkdir()
    for name in ('pubspec.yaml', 'pubspec.lock'):
        shutil.copyfile(APP / name, directory / name)


def write_archive(temporary_path, flutter, destination):
    project = temporary_path / 'project'
    pub_cache = temporary_path / 'cache'
    prepare_project(project)
    records = resolve(project, pub_cache, flutter)
    maven = Path(os.environ.get('BUSYCARDS_MAVEN_REPOSITORY', APP / 'validation/helper-maven-repository'))
    inputs = {
        "pub-cache/hosted": pub_cache / "hosted",
        "pub-cache/hosted-hashes": pub_cache / "hosted-hashes",
        "maven-repository": maven,
        "maven-wrapper": APP / "native/microsoft_auth_helper/target/wrapper",
    }
    native = (
        APP
        / ".dart_tool/hooks_runner/shared/sqlite3/build/"
        "download-cd09126c/libsqlcipher.so"
    )
    if hashlib.sha256(native.read_bytes()).hexdigest() != SQLCIPHER_SHA256:
        raise ValueError("Upstream SQLCipher hash mismatch")

    inventory: dict[str, str] = {}
    members: list[tuple[Path, str]] = []
    for prefix, root in inputs.items():
        for source in regular_files(root):
            relative = source.relative_to(root)
            if '.cache' in relative.parts or source.name.endswith('.lastUpdated') or source.name == 'resolver-status.properties':
                continue
            name = str(Path(prefix) / relative)
            inventory[name] = hashlib.sha256(source.read_bytes()).hexdigest()
            members.append((source, name))
    for relative, name in bundle_paths().items():
        record = records[name]
        mirror = mirror_path(pub_cache, name, record['url'])
        bundle = temporary_path / relative
        bundle.parent.mkdir(exist_ok=True)
        reference = f"refs/tags/v{record['version']}"
        git(mirror, 'bundle', 'create', str(bundle), reference)
        inventory[relative] = hashlib.sha256(bundle.read_bytes()).hexdigest()
        members.append((bundle, relative))
    native_name = "native/libsqlcipher.x64.linux.so"
    inventory[native_name] = SQLCIPHER_SHA256
    members.append((native, native_name))

    manifest = temporary_path / "manifest.json"
    pending_archive = temporary_path / destination.name
    manifest.write_text(
        json.dumps({"schema": 2, "files": inventory}, indent=2) + "\n"
    )
    with pending_archive.open("wb") as raw, gzip.GzipFile(
        filename="", mode="wb", fileobj=raw, mtime=EPOCH
    ) as zipped, tarfile.open(fileobj=zipped, mode="w") as archive:
        directories = {"inputs"}
        for _, name in members:
            parts = Path("inputs", name).parts
            directories.update(
                str(Path(*parts[:index]))
                for index in range(2, len(parts))
            )
        for name in sorted(directories):
            add_directory(archive, name)
        add_file(archive, manifest, "inputs/manifest.json")
        for source, name in sorted(members, key=lambda value: value[1]):
            add_file(archive, source, str(Path("inputs") / name))
    extracted = temporary_path / 'restored'
    with tarfile.open(pending_archive) as archive:
        archive.extractall(extracted, filter='data')
    offline_project = temporary_path / 'offline-project'
    offline_cache = temporary_path / 'empty-cache'
    prepare_project(offline_project)
    offline_cache.mkdir()
    restore_inputs(extracted / 'inputs', offline_project, offline_cache, offline_project / 'maven')
    restored = resolve(offline_project, offline_cache, flutter, offline=True)
    if any(restored[name]['revision'] != record['revision'] for name, record in records.items()):
        raise ValueError('Offline Git resolution differs from online resolution')
    with pending_archive.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    size = pending_archive.stat().st_size
    os.replace(pending_archive, destination)
    return {'file': destination.name, 'inputs': len(inventory), 'bytes': size, 'sha256': digest}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--flutter', default=os.environ.get('FLUTTER', 'flutter'))
    args = parser.parse_args()
    flutter = Path(shutil.which(args.flutter) or args.flutter).resolve(strict=True)
    output = APP / 'validation/artifacts'
    temporary_root = APP / 'validation/tmp'
    output.mkdir(parents=True, exist_ok=True)
    temporary_root.mkdir(parents=True, exist_ok=True)
    destination = output / 'busycards-0.1.0-offline-inputs.tar.gz'
    with tempfile.TemporaryDirectory(dir=temporary_root) as temporary:
        manifest = write_archive(Path(temporary), flutter, destination)
    print(json.dumps(manifest))


if __name__ == '__main__':
    main()

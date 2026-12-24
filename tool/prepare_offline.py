#!/usr/bin/env python3
"""Verify and copy a portable public dependency bundle into this extraction."""
import hashlib
import json
import os
from pathlib import Path
from pathlib import PurePosixPath
import re
import shutil
import subprocess
import stat
import sys
import tempfile

from verify_shared_dependencies import SHARED, git, shared_locks

APP=Path(__file__).resolve().parents[1]
SQLCIPHER_SHA256='cd09126c9e85191f2b4f57e6c0bcd232c7481f56fb1d659b79374ccad21bfef9'
INPUT_DIRECTORIES={'pub-cache','maven-repository','maven-wrapper','native','git-bundles'}

def verify_inputs(inputs):
    """Validate the complete extracted inventory before touching destinations."""
    actual=set()
    def inventory(directory):
        with os.scandir(directory) as entries:
            for entry in entries:
                path=Path(entry.path)
                info=entry.stat(follow_symlinks=False)
                if stat.S_ISLNK(info.st_mode):raise ValueError('Input symlinks are forbidden')
                if stat.S_ISDIR(info.st_mode):
                    inventory(path)
                elif stat.S_ISREG(info.st_mode):
                    if info.st_nlink != 1:raise ValueError('Input hardlinks are forbidden')
                    actual.add(path.relative_to(inputs).as_posix())
                else:raise ValueError('Input special files are forbidden')
    if inputs.is_symlink() or not inputs.is_dir():raise ValueError('Inputs must be an ordinary directory')
    inventory(inputs)
    if 'manifest.json' not in actual:raise ValueError('Input manifest missing')
    manifest=json.loads((inputs/'manifest.json').read_text())
    if not isinstance(manifest,dict) or manifest.get('schema') != 2:
        raise ValueError('Invalid offline input manifest schema')
    files=manifest.get('files')
    if not isinstance(files,dict):raise ValueError('Invalid input manifest')
    for name,expected in files.items():
        if not isinstance(name,str):raise ValueError('Invalid manifest input path')
        path=PurePosixPath(name)
        if (not name or '\\' in name or '\0' in name or path.is_absolute()
                or '..' in path.parts or path.as_posix()!=name
                or len(path.parts)<2 or path.parts[0] not in INPUT_DIRECTORIES
                or (path.parts[0]=='pub-cache' and
                    (len(path.parts)<4 or path.parts[1] not in {'hosted','hosted-hashes'} or path.parts[2]!='pub.dev'))
                or (path.parts[0]=='git-bundles' and name not in bundle_paths())
                or (path.parts[0]=='native' and name!='native/libsqlcipher.x64.linux.so')
                or not isinstance(expected,str) or not re.fullmatch('[0-9a-f]{64}',expected)):
            raise ValueError('Invalid manifest input path or checksum')
    if actual != set(files)|{'manifest.json'}:
        raise ValueError('Input inventory does not match manifest')
    for name,expected in files.items():
        file=inputs/name
        with file.open('rb') as stream:actual_hash=hashlib.file_digest(stream,'sha256').hexdigest()
        if actual_hash!=expected:raise ValueError('Input checksum mismatch: '+name)
    native_name='native/libsqlcipher.x64.linux.so'
    if files.get(native_name)!=SQLCIPHER_SHA256:
        raise ValueError('Upstream SQLCipher hash mismatch')
    return files

def copy_verified(source,destination,expected):
    """Copy independent, hash-checked bytes; preserve required execute bits."""
    info=source.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError('Input changed after verification')
    destination.parent.mkdir(parents=True,exist_ok=True)
    temporary=None
    try:
        with source.open('rb') as original,tempfile.NamedTemporaryFile(dir=destination.parent,delete=False) as output:
            temporary=Path(output.name)
            digest=hashlib.sha256()
            while chunk:=original.read(2*1024*1024):
                digest.update(chunk);output.write(chunk)
        if digest.hexdigest()!=expected:raise ValueError('Input changed after verification')
        temporary.chmod(info.st_mode&0o777)
        os.replace(temporary,destination)
    finally:
        if temporary is not None:temporary.unlink(missing_ok=True)

def bundle_paths():
    return {f'git-bundles/{name}.bundle': name for name in SHARED}


def mirror_path(cache, name, url):
    # Dart Pub identifies canonical mirrors by SHA-1 of the repository URL.
    key = hashlib.sha1(url.encode()).hexdigest()
    return cache / 'git/cache' / f'{name}-{key}'


def restore_mirrors(inputs, records, temporary):
    for relative, name in bundle_paths().items():
        record = records[name]
        bundle = inputs / relative
        reference = f"refs/tags/v{record['version']}"
        refs = git(temporary, 'bundle', 'list-heads', str(bundle), text=True).splitlines()
        if len(refs) != 1 or refs[0].split()[1:] != [reference]:
            raise ValueError(f'Unexpected Git bundle refs for {name}')
        mirror = mirror_path(temporary, name, record['url'])
        mirror.parent.mkdir(parents=True, exist_ok=True)
        git(temporary, 'init', '--quiet', '--bare', '--template=', str(mirror))
        git(mirror, 'fetch', '--quiet', '--no-tags', str(bundle), f'{reference}:{reference}')
        if (git(mirror, 'cat-file', '-t', reference, text=True).strip() != 'tag'
                or git(mirror, 'rev-parse', reference + '^{}', text=True).strip() != record['revision']):
            raise ValueError(f'Git bundle tag differs from pubspec.lock for {name}')
        git(mirror, 'update-ref', '--no-deref', 'HEAD', record['revision'])
        git(mirror, 'config', 'remote.origin.url', record['url'])
        git(mirror, 'config', 'remote.origin.fetch', '+refs/*:refs/*')
        git(mirror, 'config', 'remote.origin.mirror', 'true')
        (mirror / 'FETCH_HEAD').unlink(missing_ok=True)
        git(mirror, 'fsck', '--full', '--no-reflogs')


def restore_inputs(inputs, app, cache, maven):
    files = verify_inputs(inputs)
    if not bundle_paths().keys() <= files.keys():
        raise ValueError('Shared library Git bundles are missing from the offline inputs')
    if cache.exists() and (not cache.is_dir() or any(cache.iterdir())):
        raise ValueError('Restore offline inputs into an empty Pub cache')
    records = shared_locks(app)
    destinations = {
        'pub-cache': cache,
        'maven-repository': maven,
        'maven-wrapper': app / 'native/microsoft_auth_helper/target/wrapper',
    }
    with tempfile.TemporaryDirectory(prefix='busycards-git-inputs-') as temporary:
        staging = Path(temporary)
        for name in bundle_paths():
            copy_verified(inputs / name, staging / name, files[name])
        restore_mirrors(staging, records, staging)
        for name, expected in sorted(files.items()):
            parts = PurePosixPath(name).parts
            if parts[0] == 'git-bundles':
                continue
            if parts[0] == 'native':
                target = app / '.dart_tool/hooks_runner/shared/sqlite3/build/download-cd09126c/libsqlcipher.so'
            else:
                target = destinations[parts[0]].joinpath(*parts[1:])
            copy_verified(inputs / name, target, expected)
        shutil.copytree(staging / 'git', cache / 'git')
    return len(files)


def main():
    if len(sys.argv) != 2:
        raise SystemExit('Usage: prepare_offline.py <extracted-inputs-directory>')
    input_path = Path(sys.argv[1]).absolute()
    if input_path.is_symlink():
        raise ValueError('Input symlinks are forbidden')
    inputs = input_path.resolve(strict=True)
    cache = Path(os.environ.get('PUB_CACHE', APP / 'validation/pub-cache')).absolute()
    if cache.is_symlink():
        raise ValueError('Pub cache symlinks are forbidden')
    maven = Path(os.environ.get('BUSYCARDS_MAVEN_REPOSITORY', APP / 'validation/helper-maven-repository')).resolve()
    count = restore_inputs(inputs, APP, cache, maven)
    print(f'Verified and restored {count:,} offline inputs into {cache}. Set PUB_CACHE and BUSYCARDS_MAVEN_REPOSITORY to the restored directories.')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        raise SystemExit(str(error))

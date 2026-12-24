# Build and source provenance

This report records the historical Milestone 1 source layout. See the
[BusyCards README](../../README.md) for the current build and offline inputs.


Access/build date: 2026-10-04. The original BusyMax, BusyBox and BusyFiles repositories supplied read-only source and public dependency-artifact reference information. No resolution/build/test/generator was run in an original. No private donor application source is imported at runtime; source copies are ordinary independent files in the four new targets. See donor-map.md and read-only-verification.md.

## Toolchain and pins

Flutter 3.47.5, framework 6a19cca56475dbfba1478ee68d7bd0c2ef891da1; Dart 3.13.4; Temurin Java 25.0.1; Maven 3.10.0 from the app-owned wrapper. The independently copied SDK is validation/toolchain/flutter and is not shipped in release/source archives. Builds require these host tools, Python 3, clang/CMake/Ninja/pkg-config and GTK 3/libhandy/libsecret development libraries. Exact dependency resolutions are the four pubspec.lock files, Java pom.xml and dependency-checksums.sha256. CI requests these versions and validates enforcer minimum Java 25.0.1.

Hosted dependencies resolve through pub.dev and Maven Central. New targets use XML 7.0.1, Riverpod 3.4.3 in the Flutter app, googleapis 17.0.0, HTTP 1.6.0, Yaru 10.2.0 and sqlite3 3.6.0 with SQLCipher build hooks. No pin was downgraded in a donor. Independent offline resolutions use --enforce-lockfile and a dedicated public-artifact cache, then archives supply that cache as optional portable inputs. It contains only public hosted packages/hash records, public Maven artifacts/wrapper and one verified native library; no SDK, app credentials/data or donor generated application files. The source does not depend on a developer’s original/private cache.

SQLCipher download URL: https://github.com/simolus3/sqlite3.dart/releases/download/sqlite3-3.6.0/libsqlcipher.x64.linux.so . SHA-256 cd09126c9e85191f2b4f57e6c0bcd232c7481f56fb1d659b79374ccad21bfef9 is embedded in the resolved upstream package’s asset hashes and checked by prepare_offline.py. The independent binary copy matched it. Online SLSA attestation retrieval and online vulnerability audit could not complete in this restricted network; hash verification is not a claim of a completed online provenance/audit check.

## Rebuilding the sibling layout

Extract busycards-0.1.0-source.tar.gz into an empty directory. It contains busystack_dav/, busystack_graph/, busystack_contacts/ and busycards/ as siblings. No root workspace is added. Connected hosts use `python3 tool/verify.py --flutter /path/to/flutter/bin/flutter` from busycards. Offline hosts first extract busycards-0.1.0-offline-inputs.tar.gz elsewhere, run `python3 tool/prepare_offline.py /path/to/inputs`, then set PUB_CACHE and BUSYCARDS_MAVEN_REPOSITORY to this extraction’s validation directories and pass --offline. prepare_offline verifies every file before copying it; it creates independent files, not links to the original build’s caches. Tests/builds never require an original app checkout or installed app.

`python3 tool/package.py` produces local release/source archives and manifest/SHA256SUMS. Tar entries are sorted; uid/gid/names, file/directory modes and timestamps are normalized; executable files retain execute permission; gzip timestamps and header names are fixed. SOURCE_DATE_EPOCH defaults to 1790899200. Java jar outputTimestamp is fixed. Archive reproducibility and fresh-build comparison results are recorded in the milestone report. Native compile file paths are normalized with `-ffile-prefix-map`; the bundle is linked with its install-relative RPATH. Development native-assets JSON containing absolute build paths is excluded from the installed bundle. Flutter’s generated Dart plugin registrant still uses a file URI derived from its extraction prefix in this pinned SDK; the fresh-build binary comparison is reported explicitly. Do not infer cross-prefix or cross-machine bit-for-bit binaries from a successful locked source rebuild or deterministic archives.

The workflow is dispatch-only and requires an owner-approved source-bundle HTTPS URL and SHA-256. It verifies the hash, safely extracts exactly these four siblings and runs the same verifier/package command. No root/donor checkout is needed, and no workflow, package, release or registration was published. For eventual independent repository releases, distribute the four-version source bundle with relative sibling dependencies; for public package publication replace the package-to-package path dependencies with the same locked hosted versions as described in package READMEs. No publication has occurred.

Command evidence is validation/commands/results.json and linked logs. A failed verification gate is not converted into a pass by successfully producing a build artifact. All unavailable display, socket, live-provider, keyring and online-audit gates are separated in milestone-1-report.md.

The final extracted-release check caught CMake’s default directory install removing Java execute bits. The helper directory now uses source permissions and installs its distribution manifest; tar packaging normalizes public file modes while retaining execution. The corrected extracted helper version/framing and distribution checks are recorded in validation/release-content-checks.json.

## Corrective release inputs and verifier

The portable inputs archive has **17,391 dependency files plus exactly one inputs/manifest.json metadata file: 17,392 regular files total**. Directory entries are additional, not dependency files. Every listed dependency hash is verified and the complete inventory must match; unlisted files, symlinks, hardlinks, special files and unsafe paths are rejected before destination changes. The pinned SQLCipher checksum remains unchanged. Fifteen filesystem regressions cover the preparation boundary.

`tool/verify.py --output-dir validation/correction/commands` records a separate manifest without overwriting historical evidence. All 34 gates are explicit commands in the four allowlisted targets. Maven/Surefire receive java.io.tmpdir pointing into the extraction's validation/tmp; TMPDIR alone does not redirect Java temporary directories. Desktop/AppStream validation and offline-input contract tests are part of the verifier.

Current main-target commands/results are validation/correction/final-command-results.json; the independent corrected extraction writes validation/correction/fresh/busycards/validation/commands/results.json. Socket/display/Secret Service and interactive MSAL failures remain failed gates; fixture/public-input hashing and produced helper artifacts do not turn them into passes.

The helper launcher is installed at bundle/busycards-microsoft-auth. MicrosoftAuthBridge resolves exactly that sibling of Platform.resolvedExecutable; it no longer appends lib/. The registration-free helper_release_path_contract.dart uses the actual default resolver and executes the bundled version handshake after the release build. The verifier now has34gates; initial33-command evidence plus testedhelper-layoutfollowups form the explicitly combinedcurrentmanifest.

#!/usr/bin/env bash
set -euo pipefail

archive="${RUNNER_TEMP:?GitHub runner temporary directory required}/busycards-temurin-25.0.1.tar.gz"
url='https://github.com/adoptium/temurin25-binaries/releases/download/jdk-25.0.1%2B8/OpenJDK25U-jdk_x64_linux_hotspot_25.0.1_8.tar.gz'
digest=8daf77d1aacffe38c9889689bc224a13557de77559d9a5bb91991e6a298baa0d
curl --fail --silent --show-error --location --retry 3 "$url" --output "$archive"
printf '%s  %s\n' "$digest" "$archive" | sha256sum --check

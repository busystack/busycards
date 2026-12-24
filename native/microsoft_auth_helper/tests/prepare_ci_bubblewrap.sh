#!/usr/bin/env bash
set -euo pipefail

fixture=native/microsoft_auth_helper/tests/run_missing_libsecret_fixture.py
if diagnostic=$(python3 "$fixture" --probe 2>&1); then
  printf '%s\n' "$diagnostic"
  exit 0
fi
printf '%s\n' "$diagnostic" >&2

# Ubuntu supplies this confined profile for Bubblewrap on Noble. The fixture
# and subsequent helper invocations stay unprivileged on the disposable VM.
profile=/usr/share/apparmor/extra-profiles/bwrap-userns-restrict
test -r "$profile"
sudo apparmor_parser --add "$profile"
python3 "$fixture" --probe

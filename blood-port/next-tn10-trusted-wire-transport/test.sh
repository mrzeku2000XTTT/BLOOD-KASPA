#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
: "${HYDRATED_SOURCE:?set verified hydrated v2.3.0 source tree}"
: "${PINNED_GIT_SOURCE:?set source Git repository containing exact v2.3.0 commit}"
: "${BLOOD:?set Blood 0.0.22 executable}"
: "${REFERENCE_BIN:?set checksum-pinned v2.3.0 kaspad binary}"
work="$(mktemp -d "${TMPDIR:-/tmp}/blood-trusted-transport.XXXXXXXX")"
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$work/tmp"
export TMPDIR="$work/tmp" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 PYTHONDONTWRITEBYTECODE=1 BLOOD_PKG_CACHE="$work/cache"
python "$here/fixture_vectors.py" "$PINNED_GIT_SOURCE" --verify
python "$here/stage.py" "$HYDRATED_SOURCE" "$work/ws"
cd "$work/ws"
"$BLOOD" --db "$work/db" check app
"$BLOOD" --db "$work/db" lint app
"$BLOOD" --db "$work/db" build kaspa.reference.main --release -o "$work/trusted-wire"
outer="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python "$here/verify_reference.py" "$HYDRATED_SOURCE" "$work/trusted-wire" "$REFERENCE_BIN" "$outer" "$work/reference" "$work/reference.json"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python "$here/verify_fixture.py" "$HYDRATED_SOURCE" "$work/trusted-wire" "$outer" "$work/fixture" "$work/fixture.json"
cat "$work/reference.json" "$work/fixture.json"

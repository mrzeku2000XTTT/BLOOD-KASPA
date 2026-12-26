#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
BLOOD="${BLOOD:-$(command -v blood)}";export BLOOD
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-runtime-sigop.XXXXXX")"
trap 'if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then rm -rf -- "$scratch";fi' EXIT
mkdir "$scratch/tmp"
export TMPDIR="$scratch/tmp" BLOOD_PKG_CACHE="$scratch/pkg-cache" BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
if [[ "${RERUN_RUST:-0}" == 1 ]];then
 unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$here/rust_reference.py" "$scratch/rust" --check
fi
python3 "$here/stage.py" "$scratch/ws"
(
 cd "$scratch/ws"
 sha256sum -c "$here/STAGED-SHA256.txt"
 wrap=(unshare --user --map-root-user --net --pid --fork --kill-child=KILL "$BLOOD" --db "$scratch/db")
 "${wrap[@]}" check runtime
 "${wrap[@]}" lint runtime
 "${wrap[@]}" test runtime --engine vm --timeout 240
 cp "$here/native-tests.blood.native" runtime/native_tests.blood
 sha256sum -c "$here/NATIVE-STAGED-SHA256.txt"
 "${wrap[@]}" test runtime --engine native --release --timeout 240
)
unshare --user --map-root-user --net --pid --fork --kill-child=KILL "$here/privacy.sh" "$scratch/ws"

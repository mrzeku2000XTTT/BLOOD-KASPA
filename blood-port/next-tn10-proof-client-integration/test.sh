#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
src="${HYDRATED_SOURCE:-$(cd "$here/../.." && pwd)}"
[[ -f "$src/protocol/p2p/proto/messages.proto" ]] || { echo "Hydrated pinned source required"; exit 2; }
work="$(mktemp -d "${TMPDIR:-/tmp}/blood-proof-client.XXXXXXXX")"
if [[ "${KEEP_WORKSPACE:-0}" != 1 ]]; then trap 'rm -rf -- "$work"' EXIT; fi
mkdir -p "$work/tmp"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1 BLOOD_PKG_CACHE="$work/cache" TMPDIR="$work/tmp"
python3 "$here/stage.py" "$src" "$work/ws"
cd "$work/ws"
"${BLOOD:-blood}" check app
"${BLOOD:-blood}" lint app
"${BLOOD:-blood}" build kaspa.reference.main --release -o "$work/proof-client"
outer="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$here/verify_loopback.py" "$src" "$work/proof-client" "$outer" "$work/fixture" "$work/fixture-verification.json"
if [[ -n "${REFERENCE_BIN:-}" ]]; then
 unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$here/verify_reference.py" "$src" "$work/proof-client" "$REFERENCE_BIN" "$outer" "$work/ref" "$work/ref-verification.json"
fi
cat "$work/fixture-verification.json"

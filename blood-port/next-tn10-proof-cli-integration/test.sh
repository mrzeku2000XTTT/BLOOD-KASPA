#!/usr/bin/env bash
set -euo pipefail
h="$(cd "$(dirname "$0")" && pwd)"
src="${HYDRATED_SOURCE:-$(cd "$h/../.." && pwd)}"
[[ -f "$src/consensus/core/src/config/params.rs" ]] || { echo 'Hydrated pinned v2.3.0 source required'; exit 2; }
w="$(mktemp -d "${TMPDIR:-/tmp}/blood-proof-progression.XXXXXXXX")"
trap 'rm -rf -- "$w"' EXIT
mkdir "$w/tmp"
export TMPDIR="$w/tmp" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1 BLOOD_PKG_CACHE="$w/cache"
python3 "$h/stage.py" "$src" "$w/ws"
cd "$w/ws"
"${BLOOD:-blood}" check native-acquire
"${BLOOD:-blood}" lint native-acquire
"${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$w/node"
if [[ -z "${CAPTURE24_WORKSPACE:-}" ]]; then
 CAPTURE24_WORKSPACE="$w/capture24"
 python3 "$src/blood-port/tn10-unified-capture24-runtime/verify.py" "$w/node" "$CAPTURE24_WORKSPACE"
fi
python3 "$h/verify.py" "$w/node" "$src" "$CAPTURE24_WORKSPACE" "$w/qa" "$w/receipt.json"
cat "$w/receipt.json"

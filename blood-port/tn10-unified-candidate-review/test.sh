#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
src="${HYDRATED_SOURCE:-$(cd "$here/../.." && pwd)}"
test -f "$src/protocol/flows/src/ibd/negotiate.rs" || { echo 'Hydrate the pinned v2.3.0 source tree first.' >&2;exit 2; }
work="$(mktemp -d "${TMPDIR:-/tmp}/tn10-unified-candidate.XXXXXXXX")"
trap 'rm -rf -- "$work"' EXIT
mkdir "$work/tmp"
export TMPDIR="$work/tmp" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1 BLOOD_PKG_CACHE="$work/cache"
python3 "$here/stage.py" "$src" "$work/ws"
cd "$work/ws"
"${BLOOD:-blood}" check native-acquire
"${BLOOD:-blood}" lint native-acquire
"${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$work/node"
python3 "$here/verify.py" "$work/node" "$src" "$work/test" "$work/verified.json"
cat "$work/verified.json"

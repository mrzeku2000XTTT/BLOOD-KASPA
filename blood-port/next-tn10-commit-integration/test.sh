#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
src="${HYDRATED_SOURCE:?Supply existing pinned v2.3.0 proof/fixture checkout}"
work="$(mktemp -d "${TMPDIR:-/tmp}/tn10-commit-review.XXXXXXXX")"
trap 'rm -rf -- "$work"' EXIT
mkdir "$work/tmp"
export TMPDIR="$work/tmp" BLOOD_PKG_CACHE="$work/cache" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
python3 -B "$here/stage.py" "$src" "$work/ws"
cd "$work/ws"
"${BLOOD:-blood}" check commit-gate
"${BLOOD:-blood}" check native-acquire
"${BLOOD:-blood}" lint commit-gate
"${BLOOD:-blood}" test commit-gate --engine vm -k pure --timeout 120
"${BLOOD:-blood}" test commit-gate --engine native --timeout 180
"${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$work/node"
python3 -B "$here/verify_native.py" "$work/node" "$src" "$work/test" "$work/receipt.json"
cat "$work/receipt.json"

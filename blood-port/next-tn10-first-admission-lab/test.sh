#!/usr/bin/env bash
set -euo pipefail
h="$(cd "$(dirname "$0")" && pwd)"
src="${HYDRATED_SOURCE:-$(cd "$h/../.." && pwd)}"
[[ -f "$src/protocol/flows/src/ibd/flow.rs" ]] || { echo "Hydrated pinned source required"; exit 2; }
work="$(mktemp -d "${TMPDIR:-/tmp}/blood-pruning-plan.XXXXXXXX")"
if [[ "${KEEP_WORKSPACE:-0}" != 1 ]]; then trap 'rm -rf -- "$work"' EXIT; fi
mkdir -p "$work/tmp"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1 BLOOD_PKG_CACHE="$work/cache" TMPDIR="$work/tmp"
python3 "$h/stage.py" "$src" "$work/ws"
cd "$work/ws"
"${BLOOD:-blood}" check native-acquire
"${BLOOD:-blood}" lint native-acquire
"${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$work/node"
python3 "$h/verify_cli.py" "$work/node" "$src" "$work/cli"
"${BLOOD:-blood}" test native-acquire --engine vm -k 'no-shared request plan' --timeout 180
"${BLOOD:-blood}" test native-acquire --engine native --release -k 'no-shared request plan' --timeout 300

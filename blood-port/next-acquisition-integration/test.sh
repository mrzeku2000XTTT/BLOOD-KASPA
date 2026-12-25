#!/usr/bin/env bash
# Point HYDRATED_SOURCE to the reviewed BLOOD-KASPA source tree populated with
# the pinned v2.3.0 reference sources and archival fixtures; no downloads.
set -euo pipefail
h="$(cd "$(dirname "$0")" && pwd)"
src="${HYDRATED_SOURCE:-$(cd "$h/../.." && pwd)}"
[[ -f "$src/protocol/flows/src/ibd/negotiate.rs" ]] || { echo "Hydrated source with pinned v2.3.0 protocol sources required"; exit 2; }
work="$(mktemp -d "${TMPDIR:-/tmp}/blood-locator-review.XXXXXXXX")"
if [[ "${KEEP_WORKSPACE:-0}" != 1 ]]; then trap 'rm -rf -- "$work"' EXIT; fi
mkdir -p "$work/tmp"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1 BLOOD_PKG_CACHE="$work/cache" TMPDIR="$work/tmp"
python3 "$h/stage.py" "$src" "$work/ws"
cd "$work/ws"
"${BLOOD:-blood}" check native-acquire
"${BLOOD:-blood}" lint native-acquire
"${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$work/node"
python3 "$h/verify_cli.py" "$work/node" "$src" "$work/cli"
"${BLOOD:-blood}" test native-acquire --engine vm -k 'local locator' --timeout 180
"${BLOOD:-blood}" test native-acquire --engine native --release -k 'local locator' --timeout 300

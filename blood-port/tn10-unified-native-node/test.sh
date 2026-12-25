#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-unified-node.XXXXXX")"
echo "Unified native source-only stage: $scratch"
if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then trap 'rm -rf -- "$scratch"' EXIT;fi
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$scratch/tmp";export TMPDIR="$scratch/tmp" BLOOD_PKG_CACHE="$scratch/pkg-cache"
python3 "$here/stage.py" --stage "$scratch/ws"
cd "$scratch/ws"
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint native-node
"${BLOOD:-blood}" lint native-acquire
"${BLOOD:-blood}" test native-acquire --engine vm -k 'vm ' --timeout 180
"${BLOOD:-blood}" test native-acquire --engine native --release --timeout 600
"${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$scratch/blood-tn10-unified"
python3 "$here/privacy.py" "$scratch/ws"
python3 "$here/verify_acquire.py" "$scratch/blood-tn10-unified" "$scratch/runtime"
# Real local P2P/RPC test with fresh loopback-only network and PID namespace.
PROTOC="${PROTOC:-$(command -v protoc || command -v vtkprotoc-pv5.13)}"
outer="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$here/verify_loopback.py" "$scratch/blood-tn10-unified" "$scratch/runtime" "$PROTOC" "$outer" "$scratch/loopback-receipt.json"
sha256sum "$scratch/blood-tn10-unified"
if [[ -n "${OUTPUT_BIN:-}" ]];then cp "$scratch/blood-tn10-unified" "$OUTPUT_BIN";fi
if [[ -n "${OUTPUT_RECEIPT_DIR:-}" ]]; then mkdir -p "$OUTPUT_RECEIPT_DIR";cp "$scratch/runtime/acquire-receipt.json" "$scratch/loopback-receipt.json" "$OUTPUT_RECEIPT_DIR/";fi

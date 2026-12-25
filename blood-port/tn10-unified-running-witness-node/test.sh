#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-running-witness.XXXXXX")"
echo "Single running witness node source-only workspace: $scratch"
if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then trap 'rm -rf -- "$scratch"' EXIT;fi
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$scratch/tmp";export TMPDIR="$scratch/tmp" BLOOD_PKG_CACHE="$scratch/pkg-cache"
# Reuse exact previous independently linked read-only witness producer.
# This avoids compiling a duplicate producer for the same fixtures.
if [[ -z "${PRODUCER_BIN:-}" ]];then
  python3 "$here/../tn10-unified-native-node/stage.py" --stage "$scratch/producer"
  python3 "$here/../tn10-archive-witness24-producer/stage_overlay.py" --stage "$scratch/producer"
  (cd "$scratch/producer"; "${BLOOD:-blood}" build kaspa.archive_witness24_server.main --release -o "$scratch/witness-producer")
  PRODUCER_BIN="$scratch/witness-producer"
fi
PRODUCER_BIN="$(realpath "$PRODUCER_BIN")"
printf '%s  %s\n' 'a7169c987622a08f9e05d5d95343568415e8ebf8ae829c21026422500486e1c7' "$PRODUCER_BIN" | sha256sum -c -
python3 "$here/stage.py" --stage "$scratch/ws"
cd "$scratch/ws"
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint native-node
"${BLOOD:-blood}" lint native-acquire
"${BLOOD:-blood}" lint startup
"${BLOOD:-blood}" test native-node --engine vm -k 'vm isolated witness' --timeout 180
"${BLOOD:-blood}" test native-acquire --engine native --release -k 'native actual configured open lifecycle' --timeout 300
"${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$scratch/running-node"
python3 "$here/privacy.py" "$scratch/ws"
mkdir -p "$scratch/live"
python3 "$here/../tn10-public-capture24-adapter/generate.py" --check --split "$scratch/live/split"
python3 "$here/../tn10-unified-witness-intake/generate_plan.py" --check --consumer "$scratch/live/split/consumer" --emit "$scratch/live/plans"
PROTOC="${PROTOC:-$(command -v protoc || command -v vtkprotoc-pv5.13)}"
outer="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$here/verify_running.py" "$scratch/running-node" "$PRODUCER_BIN" "$scratch/live" "$PROTOC" "$outer" "$scratch/receipt.json"
sha256sum "$scratch/running-node"
if [[ -n "${OUTPUT_BIN:-}" ]];then cp "$scratch/running-node" "$OUTPUT_BIN";fi
if [[ -n "${OUTPUT_RECEIPT:-}" ]];then cp "$scratch/receipt.json" "$OUTPUT_RECEIPT";fi

#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-unified-state-ready.XXXXXX")"
echo "Unified state-readiness native stage: $scratch"
if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then trap 'rm -rf -- "$scratch"' EXIT;fi
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$scratch/tmp";export TMPDIR="$scratch/tmp" BLOOD_PKG_CACHE="$scratch/pkg-cache"
if [[ -z "${PRODUCER_BIN:-}" ]];then
 python3 "$here/../tn10-unified-native-node/stage.py" --stage "$scratch/producer"
 python3 "$here/../tn10-archive-witness24-producer/stage_overlay.py" --stage "$scratch/producer"
 (cd "$scratch/producer"; "${BLOOD:-blood}" build kaspa.archive_witness24_server.main --release -o "$scratch/producer-bin")
 PRODUCER_BIN="$scratch/producer-bin"
fi
PRODUCER_BIN="$(realpath "$PRODUCER_BIN")";printf '%s  %s\n' 'a7169c987622a08f9e05d5d95343568415e8ebf8ae829c21026422500486e1c7' "$PRODUCER_BIN" | sha256sum -c -
python3 "$here/stage.py" --stage "$scratch/ws"
cd "$scratch/ws"
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint native-node
"${BLOOD:-blood}" lint native-acquire
"${BLOOD:-blood}" test native-node --engine vm -k 'vm isolated witness' --timeout 180
"${BLOOD:-blood}" test native-acquire --engine native --release -k 'native local genesis positive only' --timeout 360
"${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$scratch/state-ready"
python3 "$here/privacy.py" "$scratch/ws"
# Reuse exact prior actual source generations when supplied, read-only
# copied in the verifier. Otherwise reproduce prior independent dynamic
# tests using this same binary (no duplicate compilation).
if [[ -z "${CAPTURE24_WORKSPACE:-}" ]];then
 CAPTURE24_WORKSPACE="$scratch/capture24";python3 "$here/../tn10-unified-capture24-runtime/verify.py" "$scratch/state-ready" "$CAPTURE24_WORKSPACE"
fi
if [[ -z "${CAPTURE32_WORKSPACE:-}" ]];then
 CAPTURE32_WORKSPACE="$scratch/capture32";python3 "$here/../tn10-unified-capture32-runtime/verify.py" "$scratch/state-ready" "$CAPTURE32_WORKSPACE"
fi
python3 "$here/verify_readiness.py" "$scratch/state-ready" "$scratch/readiness" --capture24 "$CAPTURE24_WORKSPACE" --capture32 "$CAPTURE32_WORKSPACE"
mkdir -p "$scratch/live"
python3 "$here/../tn10-public-capture24-adapter/generate.py" --check --split "$scratch/live/split"
python3 "$here/../tn10-unified-witness-intake/generate_plan.py" --check --consumer "$scratch/live/split/consumer" --emit "$scratch/live/plans"
PROTOC="${PROTOC:-$(command -v protoc || command -v vtkprotoc-pv5.13)}"
outer="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$here/verify_running_readiness.py" "$scratch/state-ready" "$PRODUCER_BIN" "$scratch/live" "$PROTOC" "$outer" "$scratch/running-receipt.json"
sha256sum "$scratch/state-ready"
if [[ -n "${OUTPUT_BIN:-}" ]];then cp "$scratch/state-ready" "$OUTPUT_BIN";fi
if [[ -n "${OUTPUT_RECEIPT_DIR:-}" ]];then mkdir -p "$OUTPUT_RECEIPT_DIR";cp "$scratch/readiness/readiness-receipt.json" "$scratch/running-receipt.json" "$OUTPUT_RECEIPT_DIR/";fi

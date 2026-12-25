#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-unified-witness.XXXXXX")"
echo "Unified witness native source-only workspace: $scratch"
if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then trap 'rm -rf -- "$scratch"' EXIT;fi
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$scratch/tmp";export TMPDIR="$scratch/tmp" BLOOD_PKG_CACHE="$scratch/pkg-cache"
# Separate source workspaces: consumer is staged and linked without any
# captured reply payload provider package.
python3 "$here/stage.py" --stage "$scratch/consumer"
cd "$scratch/consumer"
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint native-node
"${BLOOD:-blood}" lint native-acquire
"${BLOOD:-blood}" test native-node --engine vm -k 'vm isolated witness' --timeout 180
"${BLOOD:-blood}" test native-node --engine native --release -k 'vm isolated witness' --timeout 240
"${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$scratch/blood-unified-witness"
python3 "$here/privacy.py" "$scratch/consumer"
python3 "$here/../tn10-unified-native-node/stage.py" --stage "$scratch/producer"
python3 "$here/../tn10-archive-witness24-producer/stage_overlay.py" --stage "$scratch/producer"
cd "$scratch/producer"
"${BLOOD:-blood}" check witness24-server
"${BLOOD:-blood}" lint witness24-server
"${BLOOD:-blood}" build kaspa.archive_witness24_server.main --release -o "$scratch/blood-witness-producer"
mkdir -p "$scratch/live"
python3 "$here/../tn10-public-capture24-adapter/generate.py" --check --split "$scratch/live/split"
python3 "$here/generate_plan.py" --check --consumer "$scratch/live/split/consumer" --emit "$scratch/live/plans"
outer="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$here/verify_live.py" "$scratch/blood-unified-witness" "$scratch/blood-witness-producer" "$scratch/live" "$outer" "$scratch/receipt.json"
python3 "$here/attest_separation.py" "$scratch/blood-unified-witness" "$scratch/live/split/producer" "$scratch/receipt.json"
sha256sum "$scratch/blood-unified-witness" "$scratch/blood-witness-producer"
if [[ -n "${OUTPUT_BIN:-}" ]];then cp "$scratch/blood-unified-witness" "$OUTPUT_BIN";fi
if [[ -n "${OUTPUT_RECEIPT:-}" ]];then cp "$scratch/receipt.json" "$OUTPUT_RECEIPT";fi

#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
: "${ACTUAL_ARCHIVE_IBD_RECEIPT:?Supply independently verified actual native archive producer/client receipt with raw application events}"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-archive-ibd-proof.XXXXXX")"
echo "Archive proof-backed replay: $scratch"
if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then trap 'rm -rf -- "$scratch"' EXIT;fi
mkdir -p "$scratch/tmp";export TMPDIR="$scratch/tmp" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
python3 "$here/generate.py" --check --emit "$scratch/inputs"
python3 "$here/stage.py" --stage "$scratch/ws"
cd "$scratch/ws"
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint gate
"${BLOOD:-blood}" test gate --engine vm --timeout 180
"${BLOOD:-blood}" test gate --engine native --release --timeout 180
"${BLOOD:-blood}" build kaspa.archive_ibd_gate.main --release -o "$scratch/archive-ibd-replay"
python3 "$here/privacy.py" "$scratch/ws"
python3 "$here/verify_actual.py" "$scratch/archive-ibd-replay" "$ACTUAL_ARCHIVE_IBD_RECEIPT" "$scratch/inputs/local-complement.bin" "$scratch/results"
sha256sum "$scratch/archive-ibd-replay"
if [[ -n "${OUTPUT_RECEIPT:-}" ]];then cp "$scratch/results/gate-receipt.json" "$OUTPUT_RECEIPT";fi

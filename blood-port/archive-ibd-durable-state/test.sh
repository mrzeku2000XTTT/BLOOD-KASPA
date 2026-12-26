#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
: "${ACTUAL_ARCHIVE_IBD_RECEIPT:?Supply the actual independently verified native archived loopback receipt with raw 139 application events}"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-archive-ibd-durable.XXXXXX")"
echo "Archive IBD durable native scope3: $scratch"
if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then trap 'rm -rf -- "$scratch"' EXIT;fi
mkdir -p "$scratch/tmp";export TMPDIR="$scratch/tmp" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
python3 "$here/../historical-transaction-replay-later/materialize.py"
python3 "$here/../archive-ibd-proof-backed-replay/generate.py" --check --emit "$scratch/inputs"
python3 "$here/../archive-ibd-proof-backed-replay/pack_transcript.py" "$ACTUAL_ARCHIVE_IBD_RECEIPT" "$scratch/inputs"
python3 "$here/oracle.py" --check
python3 "$here/stage.py" --stage "$scratch/ws"
cd "$scratch/ws"
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint shards
"${BLOOD:-blood}" lint durable
"${BLOOD:-blood}" test shards --engine vm --timeout 180
"${BLOOD:-blood}" test shards --engine native --release --timeout 180
"${BLOOD:-blood}" build kaspa.archive_ibd_durable.main --release -o "$scratch/archive-ibd-durable"
python3 "$here/privacy.py" "$scratch/ws"
python3 "$here/verify_embedding.py" "$scratch/archive-ibd-durable" "$ACTUAL_ARCHIVE_IBD_RECEIPT" "$scratch/inputs/actual-transcript.bin"
python3 "$here/verify_durable.py" --exe "$scratch/archive-ibd-durable" --local "$scratch/inputs/local-complement.bin" --wire "$scratch/inputs/actual-transcript.bin" --out "$scratch/results"
sha256sum "$scratch/archive-ibd-durable"
if [[ -n "${OUTPUT_RECEIPT:-}" ]]; then cp "$scratch/results/verification.json" "$OUTPUT_RECEIPT";fi

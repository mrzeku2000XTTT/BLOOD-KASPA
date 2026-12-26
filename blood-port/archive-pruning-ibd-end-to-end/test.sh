#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
: "${ACTUAL_PRUNING_BUNDLE_RECEIPT:?Supply independently verified actual native same-stream proof/trusted/UTXO raw capture}"
: "${ACTUAL_ARCHIVE_IBD_RECEIPT:?Supply independently verified actual native archived ordinary IBD raw capture}"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-archive-complete.XXXXXX")"
echo "Archive end-to-end native stage: $scratch"
if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then trap 'rm -rf -- "$scratch"' EXIT;fi
mkdir -p "$scratch/tmp";export TMPDIR="$scratch/tmp" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
# Only independent canonical source and metadata plan are retained from
# producer-input generation. No generated producer responses in positives.
python3 "$here/../historical-transaction-replay-later/materialize.py"
python3 "$here/../archive-pruning-bundle-loopback/generate.py" --emit "$scratch/inputs"
rm -f "$scratch/inputs/producer-trusted.bin" "$scratch/inputs/producer-utxo.bin"
python3 "$here/../archive-ibd-proof-backed-replay/generate.py" --check --emit "$scratch/ordinary"
python3 "$here/stage.py" --stage "$scratch/ws"
cd "$scratch/ws"
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint complete
"${BLOOD:-blood}" test complete --engine vm --timeout 180
"${BLOOD:-blood}" test complete --engine native --release --timeout 180
"${BLOOD:-blood}" build kaspa.archive_complete.main --release -o "$scratch/archive-complete"
python3 "$here/privacy.py" "$scratch/ws"
python3 "$here/verify.py" --exe "$scratch/archive-complete" --bundle-capture "$ACTUAL_PRUNING_BUNDLE_RECEIPT" --ordinary-capture "$ACTUAL_ARCHIVE_IBD_RECEIPT" --source "$scratch/inputs/archive.bin" --plan "$scratch/inputs/plan.bin" --local "$scratch/ordinary/local-complement.bin" --out "$scratch/results"
sha256sum "$scratch/archive-complete"
if [[ -n "${OUTPUT_RECEIPT:-}" ]]; then cp "$scratch/results/verification.json" "$OUTPUT_RECEIPT";fi

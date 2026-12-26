#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
: "${ACTUAL_COMPLETE_IBD_RECEIPT:?Supply independently verified actual single-stream native archive proof/trusted/UTXO+ordinary IBD 456 raw application event capture}"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-archive-whole.XXXXXX")"
echo "Archive single-stream native state: $scratch"
if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then trap 'rm -rf -- "$scratch"' EXIT;fi
mkdir -p "$scratch/tmp";export TMPDIR="$scratch/tmp" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
python3 "$here/../historical-transaction-replay-later/materialize.py"
# Independent expected source/plan and local complement only. Discard any
# regenerated producer response files; no positive substitution is allowed.
python3 "$here/../archive-pruning-bundle-loopback/generate.py" --emit "$scratch/inputs"
rm -f "$scratch/inputs/producer-trusted.bin" "$scratch/inputs/producer-utxo.bin"
python3 "$here/../archive-ibd-proof-backed-replay/generate.py" --check --emit "$scratch/ordinary"
python3 "$here/stage.py" --stage "$scratch/ws"
cd "$scratch/ws"
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint complete
"${BLOOD:-blood}" test complete --engine vm --timeout 180
"${BLOOD:-blood}" test complete --engine native --release --timeout 180
"${BLOOD:-blood}" build kaspa.archive_complete.main --release -o "$scratch/archive-single-stream"
python3 "$here/privacy.py" "$scratch/ws"
# Independent actual-capture oracle + supervised real native process-kill
# harness from the separate cross-store recovery verification package.
python3 "$here/../archive-one-stream-checkpoint-recovery/oracle.py" --capture "$ACTUAL_COMPLETE_IBD_RECEIPT" --check
python3 "$here/../archive-one-stream-checkpoint-recovery/verify_recovery.py" --exe "$scratch/archive-single-stream" --capture "$ACTUAL_COMPLETE_IBD_RECEIPT" --source "$scratch/inputs/archive.bin" --plan "$scratch/inputs/plan.bin" --local "$scratch/ordinary/local-complement.bin" --out "$scratch/results"
sha256sum "$scratch/archive-single-stream"
if [[ -n "${OUTPUT_RECEIPT:-}" ]]; then cp "$scratch/results/verification.json" "$OUTPUT_RECEIPT";fi

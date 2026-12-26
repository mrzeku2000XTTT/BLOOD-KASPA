#!/usr/bin/env bash
# Verify the exact prior Blood native single-stream CLI; no network.
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)"
P="$(dirname "$H")"
: "${EXE:?Use the verified native archive-single-stream executable}"
: "${WORKDIR:?Private disk-backed workspace directory required}"
EXE="$(realpath "$EXE")"
mkdir -p "$WORKDIR";WORKDIR="$(realpath "$WORKDIR")"
T="$(mktemp -d "$WORKDIR/one-stream-checkpoint.XXXXXX")"
mkdir "$T/tmp";export TMPDIR="$T/tmp"
CAP="${ACTUAL_COMPLETE_CAPTURE:-$P/archive-complete-ibd-loopback/ACTUAL-COMPLETE-IBD.json}"
( cd "$P"; sha256sum -c "$H/SOURCE-SHA256.txt" )
python "$H/oracle.py" --capture "$CAP" --check
python "$P/archive-pruning-bundle-loopback/generate.py" --emit "$T/source"
# These producer bytes are not positive input; only independent source/plan.
rm "$T/source/producer-trusted.bin" "$T/source/producer-utxo.bin"
python "$P/archive-ibd-proof-backed-replay/generate.py" --check --emit "$T/local"
python "$H/verify_recovery.py" --exe "$EXE" --capture "$CAP" --source "$T/source/archive.bin" --plan "$T/source/plan.bin" --local "$T/local/local-complement.bin" --out "$T/runtime"
echo "Actual native recovery result: $T/runtime/verification.json"

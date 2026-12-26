#!/usr/bin/env bash
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)";P="$(dirname "$H")"
: "${BLOOD:?Verified Blood0.0.22 with native Clang/LLVM19 required}"
: "${WORKDIR:?Private disk-backed workspace}"
: "${PROOF_PREFIX:?Retained actual native joint receiver proof prefix}"
: "${STATE_PREFIX:?Retained actual native joint receiver state prefix}"
: "${INPUTS:?Existing original archive.bin plan.bin headers.bin metadata.bin local-complement.bin directory}"
BLOOD="$(realpath "$BLOOD")";mkdir -p "$WORKDIR";WORKDIR="$(realpath "$WORKDIR")"
T="$(mktemp -d "$WORKDIR/archive-offline-joint.XXXXXX")";mkdir "$T/tmp";export TMPDIR="$T/tmp" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
(cd "$P";sha256sum -c "$H/SOURCE-SHA256.txt")
python3 "$P/scalable-pruning-proof-context/materialize.py"
python3 "$P/historical-transaction-replay-later/materialize.py"
python3 "$H/stage.py" --stage "$T/ws" --network-stage "$T/net" --smt-stage "$T/smt"
(cd "$T/ws";"$BLOOD" --db "$T/db" check joint-reader;"$BLOOD" --db "$T/db" lint shards/offline_joint_reader.blood complete/offline_joint_gate.blood joint-reader;"$BLOOD" --db "$T/db" build kaspa.archive_intermediate_joint_reader.main --release -o "$T/reader")
python3 "$H/privacy.py" "$BLOOD" "$T/ws" "$T/privacy-db"
args=();if [[ -n "${ACTUAL_LOG:-}" ]]; then args+=(--actual-log "$ACTUAL_LOG");fi
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$H/verify_offline.py" --outer-network-namespace "$(readlink /proc/self/ns/net)" --exe "$T/reader" --proof-prefix "$PROOF_PREFIX" --state-prefix "$STATE_PREFIX" --source "$INPUTS/archive.bin" --plan "$INPUTS/plan.bin" --headers "$INPUTS/headers.bin" --metadata "$INPUTS/metadata.bin" --local "$INPUTS/local-complement.bin" --out "$T/runtime" "${args[@]}"
echo "Exact offline native query verification: $T/runtime/verification.json"

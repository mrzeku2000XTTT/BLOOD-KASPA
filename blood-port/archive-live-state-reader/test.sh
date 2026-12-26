#!/usr/bin/env bash
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)";P="$(dirname "$H")"
: "${BLOOD:?Use verified Blood 0.0.22 executable}"
: "${WORKDIR:?Private disk-backed workspace directory}"
: "${PROOF_PREFIX:?Retained actual live-created proof prefix required}"
: "${STATE_PREFIX:?Retained actual live-created state prefix required}"
: "${SOURCE:?Independent original archive source file}"
: "${PLAN:?Independent original trusted plan file}"
: "${LOCAL:?Independent original local complement file}"
BLOOD="$(realpath "$BLOOD")";mkdir -p "$WORKDIR";WORKDIR="$(realpath "$WORKDIR")"
T="$(mktemp -d "$WORKDIR/archive-live-reader.XXXXXX")";mkdir "$T/tmp";export TMPDIR="$T/tmp"
CAP="${ACTUAL_LIVE_CAPTURE:-$P/archive-live-ibd-state-loopback/ACTUAL-LIVE-STATE-IBD.json}"
RECEIPT="${ACTUAL_LIVE_RECEIPT:-$P/archive-live-ibd-state-loopback/VERIFICATION.json}"
(cd "$P";sha256sum -c "$H/SOURCE-SHA256.txt")
python "$H/stage.py" --stage "$T/ws"
(
 cd "$T/ws"
 "$BLOOD" check reader-cli
 "$BLOOD" lint shards/archive_reader.blood complete/archive_reader.blood reader-cli
 "$BLOOD" test reader-cli --engine vm
 "$BLOOD" test reader-cli --engine native --release
 "$BLOOD" build kaspa.archive_live_state_reader.main --release -o "$T/archive-live-state-reader"
)
python "$H/privacy.py" --blood "$BLOOD" --stage "$T/ws"
outer="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python "$H/verify_reader.py" --outer-network-namespace "$outer" --exe "$T/archive-live-state-reader" --live-capture "$CAP" --live-receipt "$RECEIPT" --proof-prefix "$PROOF_PREFIX" --state-prefix "$STATE_PREFIX" --source "$SOURCE" --plan "$PLAN" --local "$LOCAL" --out "$T/runtime"
echo "Actual verified read-only result: $T/runtime/verification.json"

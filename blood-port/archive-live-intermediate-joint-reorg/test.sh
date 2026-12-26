#!/usr/bin/env bash
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)";P="$(dirname "$H")";OLD="$P/archive-live-intermediate-reorg"
: "${BLOOD:?Use verified Blood0.0.22 with native Clang/LLVM19}"
: "${WORKDIR:?Private disk-backed work directory}"
BLOOD="$(realpath "$BLOOD")";mkdir -p "$WORKDIR";WORKDIR="$(realpath "$WORKDIR")"
T="$(mktemp -d "$WORKDIR/archive-live-joint.XXXXXX")";mkdir "$T/tmp";export TMPDIR="$T/tmp"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
(cd "$P";sha256sum -c "$H/SOURCE-SHA256.txt")
python3 "$P/scalable-pruning-proof-context/materialize.py"
python3 "$P/historical-transaction-replay-later/materialize.py"
python3 "$H/oracle.py" --check
if [[ -z "${INPUTS:-}" ]]; then
 python3 "$P/archive-live-smt-ibd-state-loopback/generate.py" --emit "$T/input"
 INPUTS="$T/input"
fi
INPUTS="$(realpath "$INPUTS")"
python3 "$H/stage.py" --stage "$T/ws" --network-stage "$T/net" --smt-stage "$T/smt"
(
 cd "$T/ws"
 "$BLOOD" --db "$T/db" check smt-live-client
 "$BLOOD" --db "$T/db" lint shards/joint_milestones.blood complete/live_route.blood smt-live-client
 "$BLOOD" --db "$T/db" build kaspa.archive_live_smt_client.main --release -o "$T/client"
 if [[ -z "${SERVER:-}" ]]; then "$BLOOD" --db "$T/db" build kaspa.archive_smt_full_server.main --release -o "$T/server"; fi
)
SERVER="${SERVER:-$T/server}";SERVER="$(realpath "$SERVER")"
python3 "$H/privacy.py" "$BLOOD" "$T/ws" "$T/privacy-db"
if [[ -z "${LEGACY_CLIENT:-}" ]]; then
 python3 "$OLD/stage.py" --stage "$T/old-ws" --network-stage "$T/old-net" --smt-stage "$T/old-smt"
 (cd "$T/old-ws";"$BLOOD" --db "$T/legacy-db" check smt-live-client;"$BLOOD" --db "$T/legacy-db" build kaspa.archive_live_smt_client.main --release -o "$T/legacy-client")
 LEGACY_CLIENT="$T/legacy-client"
fi
LEGACY_CLIENT="$(realpath "$LEGACY_CLIENT")"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$H/verify_joint.py" --outer-namespace "$(readlink /proc/self/ns/net)" --server "$SERVER" --client "$T/client" --legacy-client "$LEGACY_CLIENT" --inputs "$INPUTS" --run-root "$T/runtime" --receipt "$T/verification.json"
echo "Actual native scoped joint map/state receipt: $T/verification.json"

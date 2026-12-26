#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
blood="$(command -v blood)"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-smt-depth-virtual.XXXXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT
export TMPDIR="$scratch/tmp"
mkdir "$TMPDIR"
python3 "$here/../scalable-pruning-proof-context/materialize.py"
python3 "$here/../historical-transaction-replay-later/materialize.py"
python3 "$here/virtual_oracle.py" --check
python3 "$here/../archive-live-smt-ibd-state-loopback/generate.py" --emit "$scratch/input"
python3 "$here/stage.py" --stage "$scratch/ws" --network-stage "$scratch/net" --smt-stage "$scratch/smt"
(
 cd "$scratch/ws"
 "$blood" --db "$scratch/db" check smt-live-client
 for name in scaled complete smt-live-client smt-live-server; do "$blood" --db "$scratch/db" lint "$name"; done
 "$blood" --db "$scratch/db" test scaled --engine vm -k 'vm actual original current' --timeout 180
 "$blood" --db "$scratch/db" test scaled --engine native --release -k 'vm actual original current' --timeout 300
 "$blood" --db "$scratch/db" build kaspa.archive_live_smt_client.main --release -o "$scratch/client"
 "$blood" --db "$scratch/db" build kaspa.archive_smt_full_server.main --release -o "$scratch/server"
)
python3 "$here/privacy.py" "$blood" "$scratch/ws" "$scratch/db"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$here/verify_live.py" --outer-namespace "$(readlink /proc/self/ns/net)" --server "$scratch/server" --client "$scratch/client" --inputs "$scratch/input" --run-root "$scratch/runtime" --receipt "$scratch/verification.json"

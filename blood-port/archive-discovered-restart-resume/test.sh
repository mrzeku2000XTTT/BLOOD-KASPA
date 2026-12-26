#!/bin/bash
set -euo pipefail
: "${BLOOD:?set pinned native compiler absolute path}"
D=$(cd "$(dirname "$0")" && pwd); P=$(dirname "$D")
W=$1; mkdir "$W"; W=$(realpath "$W"); mkdir "$W/tmp"
export TMPDIR="$W/tmp" PYTHONDONTWRITEBYTECODE=1 BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
python "$P/archive-dynamic-restart-resume/restart_oracle.py"
python "$D/stage.py" --stage "$W/ws" --net "$W/net" --smt "$W/smt"
(cd "$W/ws"
 "$BLOOD" --db "$W/db" check dynamic-receiver
 "$BLOOD" --db "$W/db" lint dynamic-receiver
 if ! "$BLOOD" --db "$W/db" test dynamic-receiver --engine vm --timeout 180 > "$W/vm.log" 2>&1; then
  grep 'VM byte cap spent (67108864)' "$W/vm.log"; grep 'picked=7 executed=6 passed=6 failed=0 skipped=0 refused=1' "$W/vm.log"
 fi
 "$BLOOD" --db "$W/db" test dynamic-receiver --engine native --release --timeout 300
 "$BLOOD" --db "$W/db" build kaspa.archive_dynamic.main --release -o "$W/requester"
 "$BLOOD" --db "$W/db" build kaspa.peer_addresses.main --release -o "$W/discovery"
 "$BLOOD" --db "$W/db" build kaspa.archive_live_smt_client.main --release -o "$W/server"
 "$BLOOD" --db "$W/db" build kaspa.archive_smt_full_server.main --release -o "$W/producer"
) > "$W/compiler.log" 2>&1
python "$P/archive-dynamic-restart-resume/check_privacy.py" --source "$W/ws" --stage "$W/privacy-restart" --db "$W/privacy-restart-db" --blood "$BLOOD" --receipt "$W/privacy-restart.json"
python "$P/peer-discovery-reconnect-loopback/check_privacy.py" --source "$W/ws" --stage "$W/privacy-discovery" --db "$W/privacy-discovery-db" --blood "$BLOOD" --receipt "$W/privacy-discovery.json"
python "$P/archive-live-smt-ibd-state-loopback/generate.py" --emit "$W/input"
python "$P/archive-live-dynamic-reconnect/generate.py" --emit "$W/plans"
for role in requester discovery;do
 python "$P/archive-live-dynamic-reconnect/check_absence.py" --producer "$W/producer" --server "$W/server" --requester "$W/$role" --inputs "$W/input" --local "$W/plans/local-prefix.bin" > "$W/absence-$role.json"
done
mkdir "$W/run"; outer=$(readlink /proc/self/ns/net)
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python "$D/verify_live.py" --outer-namespace "$outer" --producer "$W/producer" --server "$W/server" --requester "$W/requester" --discovery "$W/discovery" --inputs "$W/input" --plans "$W/plans" --run-root "$W/run" --receipt "$W/receipt.json" --capture "$W/ACTUAL-DISCOVERED-RESTART.json"

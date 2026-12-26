#!/bin/bash
set -euo pipefail
: "${BLOOD:?set verified pinned compiler absolute path}"
D=$(cd "$(dirname "$0")" && pwd); P=$(dirname "$D"); W=$1; mkdir "$W"; W=$(realpath "$W"); mkdir "$W/tmp"
export TMPDIR="$W/tmp" PYTHONDONTWRITEBYTECODE=1 BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
python "$P/archive-sparse-peer-restart/sparse_oracle.py"
python "$P/archive-dynamic-admission/generate.py" --emit "$W/companion"
python "$D/stage.py" --stage "$W/ws" --net "$W/net" --smt "$W/smt"
python "$D/cold_stage.py" --stage "$W/coldws" --net "$W/coldnet" --smt "$W/coldsmt"
(cd "$W/ws"
 "$BLOOD" --db "$W/db" check dynamic-receiver
 "$BLOOD" --db "$W/db" check smt-live-client
 "$BLOOD" --db "$W/db" lint dynamic-receiver
 "$BLOOD" --db "$W/db" lint smt-live-client
 "$BLOOD" --db "$W/db" test dynamic-receiver --engine vm --timeout 180
 "$BLOOD" --db "$W/db" test dynamic-receiver --engine native --release --timeout 300
 "$BLOOD" --db "$W/db" build kaspa.archive_dynamic.main --release -o "$W/requester"
 "$BLOOD" --db "$W/db" build kaspa.peer_addresses.main --release -o "$W/discovery"
 "$BLOOD" --db "$W/db" build kaspa.archive_live_smt_client.main --release -o "$W/server"
 "$BLOOD" --db "$W/db" build kaspa.archive_smt_full_server.main --release -o "$W/producer"
) > "$W/compiler.log" 2>&1
(cd "$W/coldws"
 "$BLOOD" --db "$W/cold-db" check dynamic-receiver
 "$BLOOD" --db "$W/cold-db" lint dynamic-receiver
 "$BLOOD" --db "$W/cold-db" test dynamic-receiver --engine vm --timeout 180
 "$BLOOD" --db "$W/cold-db" test dynamic-receiver --engine native --release --timeout 300
 "$BLOOD" --db "$W/cold-db" build kaspa.archive_dynamic.main --release -o "$W/cold-reader"
) > "$W/cold-compiler.log" 2>&1
python "$D/check_privacy.py" --source "$W/ws" --stage "$W/privacy" --db "$W/privacy-db" --blood "$BLOOD" --receipt "$W/privacy.json"
python "$D/check_privacy.py" --cold --source "$W/coldws" --stage "$W/cold-privacy" --db "$W/cold-privacy-db" --blood "$BLOOD" --receipt "$W/cold-privacy.json"
python "$P/archive-live-smt-ibd-state-loopback/generate.py" --emit "$W/input"
python "$P/archive-live-dynamic-reconnect/generate.py" --emit "$W/plans"
for role in requester discovery cold-reader;do
 python "$P/archive-live-dynamic-reconnect/check_absence.py" --producer "$W/producer" --server "$W/server" --requester "$W/$role" --inputs "$W/input" --local "$W/plans/local-prefix.bin" > "$W/absence-$role.json"
done
mkdir "$W/run"; outer=$(readlink /proc/self/ns/net)
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python "$D/verify_live.py" --outer-namespace "$outer" --producer "$W/producer" --server "$W/server" --requester "$W/requester" --cold-reader "$W/cold-reader" --discovery "$W/discovery" --inputs "$W/input" --plans "$W/plans" --supplement "$W/companion/local319-archive.bin" --run-root "$W/run" --receipt "$W/receipt.json" --capture "$W/ACTUAL-COLD-INVERSE.json"

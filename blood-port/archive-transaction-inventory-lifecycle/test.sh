#!/bin/bash
set -euo pipefail
: "${BLOOD:?set verified pinned compiler absolute path}"
D=$(cd "$(dirname "$0")" && pwd); P=$(dirname "$D"); W=$1; mkdir "$W"; W=$(realpath "$W"); mkdir "$W/tmp"
export TMPDIR="$W/tmp" PYTHONDONTWRITEBYTECODE=1 BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
(cd "$P/..";sha256sum -c "$D/SOURCE-SHA256.txt")
python "$D/generate.py" --check
python "$P/archive-transaction-request-scheduler/stage.py" --stage "$W/base"
python "$D/stage.py" --base "$W/base" --stage "$W/ws"
(cd "$W/ws";
 "$BLOOD" --db "$W/db" check mempool
 "$BLOOD" --db "$W/db" lint mempool
 "$BLOOD" --db "$W/db" test mempool --engine vm --timeout 120
 "$BLOOD" --db "$W/db" test mempool --engine native --release --timeout 180
 "$BLOOD" --db "$W/db" build kaspa.mempool_validation.main --release -o "$W/inventory"
) > "$W/compiler.log" 2>&1
python "$D/check_privacy.py" --stage "$W/ws" --blood "$BLOOD" --db "$W/db" --receipt "$W/privacy.json"
outer=$(readlink /proc/self/ns/net)
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python "$D/verify_live.py" --outer-namespace "$outer" --binary "$W/inventory" --run-root "$W/run" --receipt "$W/receipt.json" --private-capture "$W/ACTUAL-INVENTORY.json"

#!/bin/bash
set -euo pipefail
: "${BLOOD:?set verified pinned compiler absolute path}"
D=$(cd "$(dirname "$0")" && pwd); P=$(dirname "$D"); W=$1; mkdir "$W"; W=$(realpath "$W"); mkdir "$W/tmp"
export TMPDIR="$W/tmp" PYTHONDONTWRITEBYTECODE=1 BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
(cd "$P/..";sha256sum -c "$D/SOURCE-SHA256.txt")
python "$P/archive-scope7-cold-inverse/cold_stage.py" --stage "$W/cold" --net "$W/cold-net" --smt "$W/cold-smt"
python "$P/archive-scope7-provenance-api/stage.py" --base "$W/cold" --stage "$W/provenance"
python "$D/stage.py" --base "$W/provenance" --stage "$W/ws"
(cd "$W/ws";
 "$BLOOD" --db "$W/db" check dynamic-receiver
 "$BLOOD" --db "$W/db" lint dynamic-receiver
 "$BLOOD" --db "$W/db" test dynamic-receiver --engine vm --timeout 120
 "$BLOOD" --db "$W/db" test dynamic-receiver --engine native --release --timeout 180
) > "$W/compiler.log" 2>&1
python "$D/check_privacy.py" --cold --source "$W/ws" --stage "$W/privacy" --db "$W/privacy-db" --blood "$BLOOD" --receipt "$W/privacy.json"

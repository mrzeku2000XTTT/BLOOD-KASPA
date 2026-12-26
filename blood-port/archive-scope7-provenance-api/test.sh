#!/bin/bash
set -euo pipefail
: "${BLOOD:?set verified pinned compiler absolute path}"
D=$(cd "$(dirname "$0")" && pwd); P=$(dirname "$D"); W=$1; prior=$(realpath "$2"); run=$(realpath "${3:-$prior/run}"); mkdir "$W"; W=$(realpath "$W"); mkdir "$W/tmp"
export TMPDIR="$W/tmp" PYTHONDONTWRITEBYTECODE=1 BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
(cd "$(dirname "$P")"; sha256sum -c "$D/SOURCE-SHA256.txt")
python "$P/archive-scope7-cold-inverse/cold_stage.py" --stage "$W/base" --net "$W/base-net" --smt "$W/base-smt"
python "$D/stage.py" --base "$W/base" --stage "$W/ws"
(cd "$W/ws";
 "$BLOOD" --db "$W/db" check dynamic-receiver
 "$BLOOD" --db "$W/db" lint dynamic-receiver
 "$BLOOD" --db "$W/db" test dynamic-receiver --engine vm --timeout 180
 "$BLOOD" --db "$W/db" test dynamic-receiver --engine native --release --timeout 240
 "$BLOOD" --db "$W/db" build kaspa.archive_dynamic.main --release -o "$W/provenance"
) > "$W/compiler.log" 2>&1
python "$D/check_privacy.py" --cold --source "$W/ws" --stage "$W/privacy" --db "$W/privacy-db" --blood "$BLOOD" --receipt "$W/privacy.json"
H="$run/peer-full"; I="$run/isolated-cold-copy"; outer=$(readlink /proc/self/ns/net)
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python "$D/verify_scope7.py" --outer-namespace "$outer" --binary "$W/provenance" --prior-receipt "$prior/receipt.json" --old "$H/record" --fresh "$H/coldproof" --high "$H/joint" --inverse "$I/joint" --local "$H/local-prefix.bin" --complement "$prior/companion/local319-archive.bin" --receipt "$W/receipt.json"

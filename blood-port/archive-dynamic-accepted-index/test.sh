#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 7 ]]; then echo "usage: BLOOD=/path/blood $0 FRESH_SCRATCH LOCAL211 COMPLEMENT319 ACTUAL_CANDIDATE_PREFIX ACTUAL_JOINT_PREFIX ACTUAL_METADATA_DIR ACTUAL_BODY_INDEX_DIR" >&2; exit 2; fi
H=$(cd "$(dirname "$0")" && pwd); S=$(realpath -m "$1"); L=$(realpath "$2"); X=$(realpath "$3"); C=$(realpath -m "$4"); J=$(realpath -m "$5"); M=$(realpath "$6"); BB=$(realpath "$7")
: "${BLOOD:?set verified Blood0.0.22 compiler}"
B=$(realpath "$BLOOD"); mkdir "$S"; mkdir "$S/tmp"; export TMPDIR="$S/tmp" PYTHONDONTWRITEBYTECODE=1 BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
python "$H/oracle.py" --check
python "$H/stage.py" --stage "$S/ws" --net "$S/net" --smt "$S/smt"
cd "$S/ws"; "$B" --db "$S/db" check dynamic-receiver; "$B" --db "$S/db" lint dynamic-receiver
for e in vm native; do "$B" --db "$S/db" test dynamic-receiver -k 'accepted index canonical' --engine "$e" --timeout 180; done
python "$H/privacy.py" "$B" "$S/ws" "$S/db"
"$B" --db "$S/db" build kaspa.archive_dynamic.main --release -o "$S/accepted-index"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python "$H/verify.py" --binary "$S/accepted-index" --local "$L" --supplement "$X" --actual-candidate "$C" --actual-joint "$J" --actual-metadata "$M" --actual-body "$BB" --run-root "$S/runtime" --receipt "$S/VERIFICATION.json" --outer-namespace "$(readlink /proc/self/ns/net)"
python "$H/verify_physical.py" --index-dir "$S/runtime/accepted-index-lab-primary" --actual-candidate "$C" --actual-joint "$J" --actual-metadata "$M" --actual-body "$BB" --local "$L" --supplement "$X" --receipt "$S/VERIFICATION.json" --out "$S/PHYSICAL-VERIFICATION.json"

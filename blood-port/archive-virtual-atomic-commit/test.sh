#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 4 && $# != 5 ]]; then echo "usage: BLOOD=/path/blood $0 FRESH_SCRATCH LOCAL211 COMPLEMENT319 ACTUAL_CANDIDATE_PREFIX [VERIFIED_LEGACY_ACCEPTED_INDEX_BINARY]" >&2; exit 2; fi
H=$(cd "$(dirname "$0")" && pwd); P=$(dirname "$H"); S=$(realpath -m "$1"); L=$(realpath "$2"); X=$(realpath "$3"); C=$(realpath -m "$4")
: "${BLOOD:?set verified Blood0.0.22 compiler}"
B=$(realpath "$BLOOD"); mkdir "$S"; mkdir "$S/tmp"; export TMPDIR="$S/tmp" PYTHONDONTWRITEBYTECODE=1 BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
python "$H/oracle.py" --check; python "$H/make_pins.py" --check
if [[ $# == 5 ]]; then LEG=$(realpath "$5"); else
 python "$P/archive-dynamic-accepted-index/stage.py" --stage "$S/legacy-ws" --net "$S/legacy-net" --smt "$S/legacy-smt"
 (cd "$S/legacy-ws"; "$B" --db "$S/legacy-db" build kaspa.archive_dynamic.main --release -o "$S/legacy-reader")
 LEG="$S/legacy-reader"
fi
python "$H/stage.py" --stage "$S/ws" --net "$S/net" --smt "$S/smt"
cd "$S/ws"; "$B" --db "$S/db" check dynamic-receiver; "$B" --db "$S/db" lint dynamic-receiver
for e in vm native; do "$B" --db "$S/db" test dynamic-receiver -k 'virtual atomic marker canonical' --engine "$e" --timeout 180; done
python "$H/privacy.py" "$B" "$S/ws" "$S/db"
"$B" --db "$S/db" build kaspa.archive_dynamic.main --release -o "$S/virtual-commit"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python "$H/verify.py" --binary "$S/virtual-commit" --legacy-reader "$LEG" --local "$L" --supplement "$X" --actual-candidate "$C" --run-root "$S/runtime" --receipt "$S/VERIFICATION.json" --outer-namespace "$(readlink /proc/self/ns/net)"
python "$H/verify_physical.py" --dir "$S/runtime/virtual-commit-lab-primary" --actual-candidate "$C" --local "$L" --supplement "$X" --receipt "$S/VERIFICATION.json" --out "$S/PHYSICAL-VERIFICATION.json"

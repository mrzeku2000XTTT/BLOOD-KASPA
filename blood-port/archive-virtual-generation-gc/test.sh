#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 5 && $# != 6 ]]; then echo "usage: BLOOD=/path/blood $0 FRESH_SCRATCH LOCAL211 COMPLEMENT319 ACTUAL_CANDIDATE_PREFIX ACTUAL_VIRTUAL_STORE [VERIFIED_PRIOR_VIRTUAL_WRITER]" >&2; exit 2; fi
H=$(cd "$(dirname "$0")" && pwd); P=$(dirname "$H"); S=$(realpath -m "$1"); L=$(realpath "$2"); X=$(realpath "$3"); C=$(realpath -m "$4"); OLD=$(realpath "$5")
: "${BLOOD:?set verified Blood0.0.22 compiler}"
B=$(realpath "$BLOOD"); mkdir "$S"; mkdir "$S/tmp"; export TMPDIR="$S/tmp" PYTHONDONTWRITEBYTECODE=1 BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
python "$H/oracle.py" --check
if [[ $# == 6 ]]; then WR=$(realpath "$6"); else
 python "$P/archive-virtual-atomic-commit/stage.py" --stage "$S/writer-ws" --net "$S/writer-net" --smt "$S/writer-smt"
 (cd "$S/writer-ws"; "$B" --db "$S/writer-db" build kaspa.archive_dynamic.main --release -o "$S/writer")
 WR="$S/writer"
fi
python "$H/stage.py" --stage "$S/ws" --net "$S/net" --smt "$S/smt"
cd "$S/ws"; "$B" --db "$S/db" check dynamic-receiver; "$B" --db "$S/db" lint dynamic-receiver
for e in vm native; do "$B" --db "$S/db" test dynamic-receiver -k 'virtual GC canonical' --engine "$e" --timeout 180; done
python "$H/privacy.py" "$B" "$S/ws" "$S/db"
"$B" --db "$S/db" build kaspa.archive_dynamic.main --release -o "$S/virtual-gc"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python "$H/verify.py" --binary "$S/virtual-gc" --virtual-writer "$WR" --actual-virtual "$OLD" --actual-candidate "$C" --local "$L" --supplement "$X" --run-root "$S/runtime" --receipt "$S/VERIFICATION.json" --outer-namespace "$(readlink /proc/self/ns/net)"
python "$H/verify_physical.py" --runtime "$S/runtime" --actual-virtual "$OLD" --actual-candidate "$C" --local "$L" --supplement "$X" --receipt "$S/VERIFICATION.json" --out "$S/PHYSICAL-VERIFICATION.json"

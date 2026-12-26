#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 5 ]]; then echo "usage: BLOOD=/path/blood $0 FRESH_SCRATCH PRIOR_WRITER LOCAL_PREFIX_BIN ACTUAL_FULL_PREFIX ACTUAL_RESTART_PREFIX" >&2; exit 2; fi
H=$(cd "$(dirname "$0")" && pwd); S=$(realpath -m "$1"); W=$(realpath "$2"); L=$(realpath "$3"); F=$(realpath -m "$4"); R=$(realpath -m "$5")
: "${BLOOD:?verified Blood0.0.22 compiler required}"
B=$(realpath "$BLOOD"); mkdir "$S"; mkdir "$S/tmp"; export TMPDIR="$S/tmp" PYTHONDONTWRITEBYTECODE=1 BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
python "$H/stage.py" --stage "$S/ws" --net "$S/net" --smt "$S/smt"; cd "$S/ws"
"$B" --db "$S/db" check dynamic-receiver; "$B" --db "$S/db" lint dynamic-receiver
for e in vm native; do "$B" --db "$S/db" test dynamic-receiver -k 'candidate GC marker' --engine "$e" --timeout 180; done
python "$H/privacy.py" "$B" "$S/ws" "$S/db"
"$B" --db "$S/db" build kaspa.archive_dynamic.main --release -o "$S/gc"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python "$H/verify_gc.py" --gc "$S/gc" --writer "$W" --local "$L" --actual-full "$F" --actual-restart "$R" --run-root "$S/runtime" --receipt "$S/VERIFICATION.json" --outer-namespace "$(readlink /proc/self/ns/net)"
python "$H/verify_receipt.py" --receipt "$S/VERIFICATION.json" --runtime "$S/runtime" --actual-full "$F" --actual-restart "$R" --out "$S/PROVENANCE-VERIFICATION.json"

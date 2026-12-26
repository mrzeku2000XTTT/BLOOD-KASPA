#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 2 ]]; then echo "usage: BLOOD=/path/blood $0 FRESH_SCRATCH PRIOR_LOCAL_PREFIX_BIN" >&2; exit 2; fi
H=$(cd "$(dirname "$0")" && pwd); S=$(realpath -m "$1"); L=$(realpath "$2")
: "${BLOOD:?use verified Blood0.0.22 compiler}"
B=$(realpath "$BLOOD"); mkdir "$S"; mkdir "$S/tmp"; export TMPDIR="$S/tmp" PYTHONDONTWRITEBYTECODE=1 BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
python "$H/oracle.py" --check
python "$H/stage.py" --stage "$S/ws" --net "$S/net" --smt "$S/smt"
cd "$S/ws"
"$B" --db "$S/db" check dynamic-receiver
"$B" --db "$S/db" lint dynamic-receiver
for e in vm native; do "$B" --db "$S/db" test dynamic-receiver -k 'dynamic candidate manifest bounds' --engine "$e" --timeout 180; done
python "$H/privacy.py" "$B" "$S/ws" "$S/db"
"$B" --db "$S/db" build kaspa.archive_dynamic.main --release -o "$S/journal"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python "$H/verify.py" --journal "$S/journal" --local "$L" --run-root "$S/runtime" --receipt "$S/VERIFICATION.json" --outer-namespace "$(readlink /proc/self/ns/net)"

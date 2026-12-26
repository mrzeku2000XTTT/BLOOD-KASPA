#!/usr/bin/env bash
set -euo pipefail
# BLOOD=verified compiler binary, PATH/LD_LIBRARY_PATH/BLOOD_CC must select
# the supported native Clang19 toolchain. Supply real prior scope5 store.
if [[ $# != 3 ]]; then echo "usage: BLOOD=/path/blood $0 FRESH_SCRATCH PRIOR_P602_INPUT_DIR ACTUAL_SCOPE5_PREFIX" >&2; exit 2; fi
H=$(cd "$(dirname "$0")" && pwd)
S=$(realpath -m "$1"); I=$(realpath "$2"); A=$(realpath "$3"-active.manifest); A=${A%-active.manifest}
: "${BLOOD:?set BLOOD to verified 0.0.22 compiler}"
B=$(realpath "$BLOOD"); mkdir "$S"; mkdir "$S/tmp"; export TMPDIR="$S/tmp" PYTHONDONTWRITEBYTECODE=1 BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
python "$H/stage.py" --stage "$S/ws" --network-stage "$S/net" --smt-stage "$S/smt" --p602-stage "$S/p602"
cd "$S/ws"
for p in shards p602-join p602-offline-reader; do "$B" --db "$S/db" check "$p"; "$B" --db "$S/db" lint "$p"; done
for e in vm native; do "$B" --db "$S/db" test shards -k 'p602 reader exact' --engine "$e" --timeout 180; done
python "$H/privacy.py" "$B" "$S/ws" "$S/db"
"$B" --db "$S/db" build kaspa.archive_p602_offline_reader.main --release -o "$S/reader"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python "$H/verify_offline.py" --reader "$S/reader" --inputs "$I" --actual-prefix "$A" --run-root "$S/runtime" --receipt "$S/VERIFICATION.json" --outer-namespace "$(readlink /proc/self/ns/net)"
python "$H/verify_receipt.py" "$S/VERIFICATION.json" --out "$S/PROVENANCE-VERIFICATION.json"

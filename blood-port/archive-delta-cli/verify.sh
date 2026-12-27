#!/usr/bin/env bash
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd)
if [ "$#" -lt 3 ] || [ "$#" -gt 4 ];then
 echo 'usage: BLOOD=/verified/blood ./verify.sh BLOOD-PORT PREVIOUS-TYPED-RECONCILE NEW_SCRATCH [PREVIOUS_ACTUAL_RUNTIME]' >&2;exit 2
fi
B=$(realpath "${BLOOD:?verified Blood0.0.22 and compatible native compiler PATH required}")
P=$(realpath "$1");R=$(realpath "$2");S=$(realpath -m "$3");mkdir -m 700 "$S";mkdir -m 700 "$S/tmp"
export TMPDIR="$S/tmp" PYTHONDONTWRITEBYTECODE=1 BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
(cd "$H";sha256sum --check PACKAGE-SHA256.txt)
python3 "$H/stage.py" "$P" "$R" "$S/stage"
W="$S/stage/workspace"
(cd "$W";"$B" --db "$S/db" check joint
 "$B" --db "$S/db" lint joint/cursor.blood joint/cursor_tests.blood joint/query.blood
 "$B" --db "$S/db" test joint --engine vm --timeout 180
 "$B" --db "$S/db" test joint --engine native --release --timeout 180
 "$B" --db "$S/db" build kaspa.full_archive_joint.main --release -o "$S/archive-delta")
if [ "$#" -eq 4 ];then
 PRIOR=$(realpath "$4")
else
 BLOOD="$B" "$R/verify.sh" "$P" "$S/actual-prior"
 PRIOR="$S/actual-prior/runtime"
fi
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$H/verify_native.py" "$S/archive-delta" "$P" "$W/original-source.bin" "$PRIOR" "$S/runtime"

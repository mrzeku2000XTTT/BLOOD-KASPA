#!/usr/bin/env bash
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd)
if [ "$#" -ne 2 ]; then echo 'usage: BLOOD=/path/blood ./verify.sh /path/to/BLOOD-KASPA/blood-port NEW_SCRATCH' >&2;exit 2;fi
B=$(realpath "${BLOOD:?provide local verified Blood0.0.22 and native compiler PATH}")
P=$(realpath "$1");S=$(realpath -m "$2");mkdir -m 700 "$S";mkdir -m 700 "$S/tmp"
export TMPDIR="$S/tmp" PYTHONDONTWRITEBYTECODE=1 BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
(cd "$H";sha256sum --check PACKAGE-SHA256.txt)
python3 "$H/stage.py" "$P" "$S/stage"
W="$S/stage/workspace"
(cd "$W";"$B" --db "$S/db" check joint;"$B" --db "$S/db" lint archive-full-disk/reconcile.blood joint/driver.blood
 "$B" --db "$S/db" build kaspa.full_archive_joint.main --release -o "$S/native")
python3 "$H/privacy.py" "$B" "$W" "$S/privacy-db"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$H/verify_native.py" "$S/native" "$P" "$S/runtime"

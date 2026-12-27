#!/usr/bin/env bash
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd)
if [ "$#" != 4 ];then
 echo 'usage: BLOOD=/verified/blood [RUSTC=/local/rustc] ./verify.sh BLOOD_PORT PRIOR_DURABLE_DIFF RUST_REFERENCE NEW_SCRATCH' >&2;exit 2
fi
B=$(realpath "${BLOOD:?verified Blood0.0.22 required}");P=$(realpath "$1");D=$(realpath "$2");R=$(realpath "$3");S=$(realpath -m "$4")
mkdir -m 700 "$S";mkdir "$S/tmp"
export TMPDIR="$S/tmp" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
(cd "$H";sha256sum --check PACKAGE-SHA256.txt)
RC=();if [ -n "${RUSTC:-}" ]; then RC+=("$(realpath "$RUSTC")");fi
python3 "$H/reference.py" "$R" "$S/original" "${RC[@]}" | tee "$S/reference.json"
python3 "$H/stage.py" "$P" "$D" "$S/normal"
python3 "$H/stage.py" "$P" "$D" "$S/probe" --crash-probe
(cd "$S/normal";"$B" --db "$S/db" check app;"$B" --db "$S/db" lint app
 "$B" --db "$S/db" test app --engine vm --timeout 150
 "$B" --db "$S/db" test app --engine native --release --timeout 180
 "$B" --db "$S/db" build kaspa.diff_journal.main --release -o "$S/column-lab")
(cd "$S/probe";"$B" --db "$S/db-probe" build kaspa.diff_journal.main --release -o "$S/column-probe")
python3 "$H/privacy.py" "$B" "$S/normal" "$S/db-privacy"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$H/verify_native.py" "$S/column-lab" "$S/column-probe" "$S/runtime"

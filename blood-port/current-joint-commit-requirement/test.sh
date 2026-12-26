#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 1 ]]; then echo "usage: BLOOD=/verified/blood $0 NEW_SCRATCH" >&2; exit 2; fi
H=$(cd "$(dirname "$0")" && pwd); P=$(dirname "$H"); S=$(realpath -m "$1")
: "${BLOOD:?verified Blood 0.0.22 required}"
B=$(realpath "$BLOOD"); mkdir "$S"; mkdir "$S/tmp" "$S/retention" "$S/coordinator"
export TMPDIR="$S/tmp" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
python "$H/generate.py" --check
(cd "$P"; sha256sum --check "$(basename "$H")/SOURCE-SHA256.txt")
cp "$P/current-import-retention-preflight/"*.blood "$S/retention/"
cp "$H/"*.blood "$S/coordinator/"
printf 'Workspace{members:["retention","coordinator"],toolchain:"0.0.22"}\n' > "$S/workspace.blood"
cd "$S"
sha256sum --check "$H/STAGED-SHA256.txt"
"$B" --db "$S/db" check coordinator | tee "$S/check.log"
"$B" --db "$S/db" lint coordinator | tee "$S/lint.log"
"$B" --db "$S/db" test coordinator --engine vm --timeout 180 | tee "$S/vm.log"
"$B" --db "$S/db" test coordinator --engine native --timeout 180 | tee "$S/native.log"
python "$H/privacy.py" "$B" "$S" "$S/db" | tee "$S/privacy.log"

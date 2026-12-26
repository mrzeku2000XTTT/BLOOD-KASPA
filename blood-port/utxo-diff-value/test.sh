#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 1 ]]; then echo "usage: BLOOD=/verified/blood RUSTC=/local/rustc $0 NEW_SCRATCH" >&2; exit 2; fi
H=$(cd "$(dirname "$0")" && pwd); P=$(dirname "$H"); R=$(dirname "$P"); S=$(realpath -m "$1")
: "${BLOOD:?verified Blood 0.0.22 required}"; : "${RUSTC:?local Rust compiler required}"
B=$(realpath "$BLOOD"); RC=$(realpath "$RUSTC"); mkdir "$S"; mkdir "$S/tmp" "$S/value" "$S/diff"
export TMPDIR="$S/tmp" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
(cd "$R"; sha256sum --check "blood-port/$(basename "$H")/SOURCE-SHA256.txt")
python "$H/generate.py" --stage "$S/rust" --rustc "$RC" --check 2>&1 | tee "$S/rust.log"
cp "$P/storage-value/"*.blood "$S/value/"
cp "$H/"*.blood "$S/diff/"
printf 'Workspace{members:["value","diff"],toolchain:"0.0.22"}\n' > "$S/workspace.blood"
cd "$S"; sha256sum --check "$H/STAGED-SHA256.txt"
"$B" --db "$S/db" check diff | tee "$S/check.log"
"$B" --db "$S/db" lint diff | tee "$S/lint.log"
"$B" --db "$S/db" test diff --engine vm --timeout 180 | tee "$S/vm.log"
"$B" --db "$S/db" test diff --engine native --timeout 180 | tee "$S/native.log"
"$B" --db "$S/db" test value --engine vm --timeout 180 | tee "$S/value-vm.log"
"$B" --db "$S/db" test value --engine native --timeout 180 | tee "$S/value-native.log"
python "$H/privacy.py" "$B" "$S" "$S/db" | tee "$S/privacy.log"

#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 1 ]]; then echo "usage: BLOOD=/verified/blood RUSTC=/local/rustc $0 NEW_SCRATCH" >&2; exit 2; fi
H=$(cd "$(dirname "$0")" && pwd); R=$(dirname "$(dirname "$H")"); S=$(realpath -m "$1")
: "${BLOOD:?verified Blood 0.0.22 required}"; : "${RUSTC:?local Rust compiler required}"
B=$(realpath "$BLOOD"); RC=$(realpath "$RUSTC"); mkdir "$S"; mkdir "$S/tmp" "$S/pkg"
export TMPDIR="$S/tmp" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
(cd "$R"; sha256sum --check "blood-port/$(basename "$H")/SOURCE-SHA256.txt")
python "$H/generate.py" --stage "$S/rust" --rustc "$RC" --check 2>&1 | tee "$S/rust.log"
cp "$H/"*.blood "$S/pkg/"
(cd "$S/pkg"; sha256sum --check "$H/STAGED-SHA256.txt"; "$B" --db "$S/db" check . | tee "$S/check.log"; "$B" --db "$S/db" lint . | tee "$S/lint.log"; "$B" --db "$S/db" test . --engine vm --timeout 180 | tee "$S/vm.log"; "$B" --db "$S/db" test . --engine native --timeout 180 | tee "$S/native.log")
printf 'Workspace{members:["pkg"],toolchain:"0.0.22"}\n' > "$S/workspace.blood"
python "$H/privacy.py" "$B" "$S" "$S/privacy-db" | tee "$S/privacy.log"

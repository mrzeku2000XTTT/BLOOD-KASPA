#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 1 ]]; then echo "usage: BLOOD=/verified/blood RUSTC=/local/rustc $0 NEW_SCRATCH" >&2; exit 2; fi
H=$(cd "$(dirname "$0")" && pwd); P=$(dirname "$H"); R=$(dirname "$P"); S=$(realpath -m "$1")
: "${BLOOD:?verified Blood 0.0.22 required}"; : "${RUSTC:?local Rust compiler required}"
B=$(realpath "$BLOOD"); RC=$(realpath "$RUSTC"); mkdir "$S"; mkdir "$S/tmp" "$S/entry" "$S/value" "$S/keys" "$S/batch"
export TMPDIR="$S/tmp" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
(cd "$R"; sha256sum --check "blood-port/$(basename "$H")/SOURCE-SHA256.txt")
python "$H/generate.py" --stage "$S/rust" --rustc "$RC" --check | tee "$S/rust.log"
cp "$P/storage-value/"*.blood "$S/entry/"
cp "$P/utxo-diff-value/"*.blood "$S/value/"
cp "$P/versioned-store-keys/"*.blood "$S/keys/"
cp "$H/"*.blood "$S/batch/"
printf 'Workspace{members:["entry","value","keys","batch"],toolchain:"0.0.22"}\n' > "$S/workspace.blood"
cd "$S"; sha256sum --check "$H/STAGED-SHA256.txt"
"$B" --db "$S/db" check batch | tee "$S/check.log"
"$B" --db "$S/db" lint batch | tee "$S/lint.log"
"$B" --db "$S/db" test batch --engine vm --timeout 180 | tee "$S/vm.log"
"$B" --db "$S/db" test batch --engine native --timeout 180 | tee "$S/native.log"
python "$H/privacy.py" "$B" "$S" "$S/db" | tee "$S/privacy.log"

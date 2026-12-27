#!/usr/bin/env bash
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd)
if [ "$#" -lt 4 ]||[ "$#" -gt 5 ];then echo 'usage: BLOOD=/verified/blood RUSTC=/local/rustc ./verify.sh BLOOD_PORT PRIOR_SINGLETON_HISTORY RUST_REFERENCE NEW_SCRATCH [PREEXISTING_SYNTHETIC_SEED_BINARY]' >&2;exit 2;fi
B=$(realpath "${BLOOD:?verified Blood0.0.22 required}");RC=$(realpath "${RUSTC:?local Rust1.85.1 required}");P=$(realpath "$1");O=$(realpath "$2");R=$(realpath "$3");S=$(realpath -m "$4")
mkdir -m 700 "$S";mkdir "$S/tmp";export TMPDIR="$S/tmp" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
(cd "$H";sha256sum --check PACKAGE-SHA256.txt)
python3 "$H/reference.py" "$P" "$R" "$S/reference" "$RC" | tee "$S/reference.json"
python3 "$H/generate_tests.py" "$S/reference.json" --check
python3 "$H/stage.py" "$P" "$O" "$S/normal"
(cd "$S/normal";"$B" --db "$S/db" check app;"$B" --db "$S/db" lint app/virtual.blood app/review.blood app/entry.blood app/codec_tests.blood app/vector_tests.blood
 "$B" --db "$S/db" test app --engine vm --timeout 180
 "$B" --db "$S/db" test app --engine native --release --timeout 180
 "$B" --db "$S/db" build kaspa.singleton_history.main --release -o "$S/virtual-review")
python3 "$H/privacy.py" "$B" "$S/normal" "$S/db-privacy"
if [ "$#" -eq 5 ];then SEED=$(realpath "$5")
else
 python3 "$O/stage.py" "$P" "$S/seed-stage"; SEED="$S/synthetic-seed"
 (cd "$S/seed-stage";"$B" --db "$S/db-seed" build kaspa.singleton_history.main --release -o "$SEED")
fi
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$H/verify_native.py" "$S/virtual-review" "$SEED" "$P" "$S/reference.json" "$S/runtime"

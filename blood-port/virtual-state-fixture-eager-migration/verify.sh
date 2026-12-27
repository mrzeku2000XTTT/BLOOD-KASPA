#!/usr/bin/env bash
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd)
if [ "$#" -lt 5 ]||[ "$#" -gt 6 ];then echo 'usage: BLOOD=/verified/blood RUSTC=/local/rustc ./verify.sh BLOOD_PORT PRIOR_SINGLETON_HISTORY PRIOR_VIRTUAL_RECORD RUST_REFERENCE NEW_SCRATCH [PREVIOUS_SYNTHETIC_SEED_BINARY]' >&2;exit 2;fi
B=$(realpath "${BLOOD:?verified Blood0.0.22 required}");RC=$(realpath "${RUSTC:?local Rust1.85.1 required}");P=$(realpath "$1");O=$(realpath "$2");V=$(realpath "$3");R=$(realpath "$4");S=$(realpath -m "$5")
mkdir -m 700 "$S";mkdir "$S/tmp";export TMPDIR="$S/tmp" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
(cd "$H";sha256sum --check PACKAGE-SHA256.txt)
python3 "$H/stage.py" "$P" "$O" "$V" "$S/normal"
python3 "$H/stage.py" "$P" "$O" "$V" "$S/probe" --probe
python3 "$V/reference.py" "$P" "$R" "$S/reference" "$RC" > "$S/reference.json"
cmp "$S/reference.json" "$V/REFERENCE-RECEIPT.json"
(cd "$S/normal";"$B" --db "$S/db" check app; "$B" --db "$S/db" lint app/eager.blood app/fixture_pairs.blood app/fixture_tests.blood app/review.blood app/entry.blood
 "$B" --db "$S/db" test app --engine vm --timeout 180
 "$B" --db "$S/db" test app --engine native --release --timeout 180
 "$B" --db "$S/db" build kaspa.singleton_history.main --release -o "$S/eager")
(cd "$S/probe";"$B" --db "$S/db-probe" build kaspa.singleton_history.main --release -o "$S/eager-probe")
python3 "$H/privacy.py" "$B" "$S/normal" "$S/db-privacy"
if [ "$#" -eq 6 ];then SEED=$(realpath "$6")
else
 python3 "$O/stage.py" "$P" "$S/seed-stage";SEED="$S/synthetic-seed"
 (cd "$S/seed-stage";"$B" --db "$S/db-seed" build kaspa.singleton_history.main --release -o "$SEED")
fi
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$H/verify_native.py" "$S/eager" "$S/eager-probe" "$SEED" "$V" "$S/runtime"
cmp "$S/runtime/verification.json" "$H/VERIFICATION.json"

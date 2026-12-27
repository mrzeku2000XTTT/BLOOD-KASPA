#!/usr/bin/env bash
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd)
if [ "$#" != 3 ];then echo 'usage: BLOOD=/verified/blood RUSTC=/local/rustc ./verify.sh BLOOD_PORT RUST_REFERENCE NEW_SCRATCH' >&2;exit 2;fi
B=$(realpath "${BLOOD:?verified Blood0.0.22 required}");RC=$(realpath "${RUSTC:?local Rust1.85.1 required}")
P=$(realpath "$1");R=$(realpath "$2");S=$(realpath -m "$3");mkdir -m 700 "$S";mkdir "$S/tmp"
export TMPDIR="$S/tmp" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
(cd "$H";sha256sum --check PACKAGE-SHA256.txt)
python3 "$H/reference.py" "$P" "$R" "$S/reference" "$RC" | tee "$S/reference.json"
python3 "$H/stage.py" "$P" "$S/normal"
python3 "$H/stage.py" "$P" "$S/probe" --crash-probe
(cd "$S/normal";"$B" --db "$S/db" check app;"$B" --db "$S/db" lint app
 "$B" --db "$S/db" test app --engine vm --timeout 120
 "$B" --db "$S/db" test app --engine native --release --timeout 180
 "$B" --db "$S/db" test versioned-singleton-item --engine vm --timeout 120
 "$B" --db "$S/db" test versioned-singleton-item --engine native --release --timeout 180
 "$B" --db "$S/db" build kaspa.singleton_history.main --release -o "$S/singleton-lab")
(cd "$S/probe";"$B" --db "$S/db-probe" build kaspa.singleton_history.main --release -o "$S/singleton-probe")
python3 "$H/privacy.py" "$B" "$S/normal" "$S/db-privacy"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$H/verify_native.py" "$S/singleton-lab" "$S/singleton-probe" "$S/runtime"

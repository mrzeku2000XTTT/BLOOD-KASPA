#!/usr/bin/env bash
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd)
if [ "$#" -ne 5 ];then echo 'usage: BLOOD=/verified/blood RUSTC=/local/rustc ./verify.sh BLOOD_PORT PRIOR_SINGLETON_HISTORY RUST_REFERENCE PINNED_ARCHIVE_HEADERS_BIN NEW_SCRATCH' >&2;exit 2;fi
B=$(realpath "${BLOOD:?verified Blood0.0.22 required}");RC=$(realpath "${RUSTC:?local Rust1.85.1 required}");P=$(realpath "$1");O=$(realpath "$2");R=$(realpath "$3");ARCH=$(realpath "$4");S=$(realpath -m "$5")
mkdir -m 700 "$S";mkdir "$S/tmp";export TMPDIR="$S/tmp" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
(cd "$H";sha256sum --check PACKAGE-SHA256.txt)
python3 "$H/reference.py" "$P" "$R" "$ARCH" "$S/reference" "$RC" > "$S/reference.json"
cmp "$S/reference.json" "$H/REFERENCE-RECEIPT.json"
python3 "$H/stage.py" "$P" "$O" "$S/normal"
python3 "$H/stage.py" "$P" "$O" "$S/probe" --probe
(cd "$S/normal";"$B" --db "$S/db" check app; "$B" --db "$S/db" lint app/index.blood app/entry.blood app/tests.blood app/roster.blood
 "$B" --db "$S/db" test app --engine vm --timeout 180
 "$B" --db "$S/db" test app --engine native --release --timeout 180
 "$B" --db "$S/db" build kaspa.compact_header_index.main --release -o "$S/compact-index")
(cd "$S/probe";"$B" --db "$S/db-probe" build kaspa.compact_header_index.main --release -o "$S/compact-index-probe")
python3 "$H/privacy.py" "$B" "$S/normal" "$S/db-privacy"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$H/verify_native.py" "$S/compact-index" "$S/compact-index-probe" "$H" "$S/reference" "$S/runtime"
cmp "$S/runtime/verification.json" "$H/VERIFICATION.json"

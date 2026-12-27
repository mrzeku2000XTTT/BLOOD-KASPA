#!/usr/bin/env bash
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd)
if [ "$#" -lt 6 ]||[ "$#" -gt 7 ];then echo 'usage: BLOOD=/verified/blood RUSTC=/local/rustc ./verify.sh BLOOD_PORT PRIOR_SINGLETON_HISTORY PRIOR_COMPACT_HEADER RUST_REFERENCE PINNED_ARCHIVE_HEADERS_BIN NEW_SCRATCH [PREVIOUS_ACTUAL_COMPACT_RUNTIME]' >&2;exit 2;fi
B=$(realpath "${BLOOD:?verified Blood0.0.22 required}");RC=$(realpath "${RUSTC:?local Rust1.85.1 required}");P=$(realpath "$1");O=$(realpath "$2");C=$(realpath "$3");R=$(realpath "$4");ARCH=$(realpath "$5");S=$(realpath -m "$6")
mkdir -m 700 "$S";mkdir "$S/tmp";export TMPDIR="$S/tmp" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
(cd "$H";sha256sum --check PACKAGE-SHA256.txt)
# Exact previous source manifest first; previous original conversion
# and selected small header inputs generated from original shared file.
python3 "$H/stage.py" "$P" "$O" "$C" "$S/normal"
python3 "$H/stage.py" "$P" "$O" "$C" "$S/probe" --probe
python3 "$C/reference.py" "$P" "$R" "$ARCH" "$S/reference" "$RC" > "$S/reference.json"
cmp "$S/reference.json" "$C/REFERENCE-RECEIPT.json"
python3 "$H/offsets.py" "$C" "$ARCH" > "$S/offsets.json"
cmp "$S/offsets.json" "$H/OFFSET-RECEIPT.json"
(cd "$S/normal";"$B" --db "$S/db" check app; "$B" --db "$S/db" lint app/full.blood app/full_tests.blood app/locations.blood app/entry.blood
 "$B" --db "$S/db" test app --engine vm --timeout 180
 "$B" --db "$S/db" test app --engine native --release --timeout 180
 "$B" --db "$S/db" build kaspa.compact_header_index.main --release -o "$S/full-index")
(cd "$S/probe";"$B" --db "$S/db-probe" build kaspa.compact_header_index.main --release -o "$S/full-index-probe")
python3 "$H/privacy.py" "$B" "$S/normal" "$S/db-privacy"
if [ "$#" -eq 7 ];then OLD=$(realpath "$7")
else
 BLOOD="$B" RUSTC="$RC" "$C/verify.sh" "$P" "$O" "$R" "$ARCH" "$S/previous"
 OLD="$S/previous/runtime"
fi
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$H/verify_native.py" "$S/full-index" "$S/full-index-probe" "$C" "$H" "$ARCH" "$S/reference" "$OLD" "$S/runtime"
cmp "$S/runtime/verification.json" "$H/VERIFICATION.json"

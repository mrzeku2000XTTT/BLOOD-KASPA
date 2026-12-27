#!/usr/bin/env bash
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd)
if [ "$#" -ne 7 ]&&[ "$#" -ne 9 ];then echo 'usage: BLOOD=/verified/blood RUSTC=/local/rustc ./verify.sh BLOOD_PORT PRIOR_SINGLETON_HISTORY PRIOR_COMPACT_HEADER PRIOR_FULL_COHERENCE RUST_REFERENCE PINNED_ARCHIVE_HEADERS_BIN NEW_SCRATCH [PREVIOUS_ACTUAL_COMPACT_RUNTIME PREVIOUS_ACTUAL_REORDERED_STORE]' >&2;exit 2;fi
B=$(realpath "${BLOOD:?verified Blood0.0.22 required}");RC=$(realpath "${RUSTC:?local Rust1.85.1 required}");P=$(realpath "$1");O=$(realpath "$2");C=$(realpath "$3");F=$(realpath "$4");R=$(realpath "$5");ARCH=$(realpath "$6");S=$(realpath -m "$7")
mkdir -m 700 "$S";mkdir "$S/tmp";export TMPDIR="$S/tmp" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
(cd "$H";sha256sum --check PACKAGE-SHA256.txt)
python3 "$H/stage.py" "$P" "$O" "$C" "$F" "$S/normal"
python3 "$H/stage.py" "$P" "$O" "$C" "$F" "$S/probe" --probe
python3 "$F/offsets.py" "$C" "$ARCH" > "$S/offsets.json";cmp "$S/offsets.json" "$F/OFFSET-RECEIPT.json"
python3 "$H/reference.py" "$R" "$F" "$S/reference" "$RC" > "$S/reference.json";cmp "$S/reference.json" "$H/REFERENCE-RECEIPT.json"
(cd "$S/normal";"$B" --db "$S/db" check app; "$B" --db "$S/db" lint app/relations.blood app/relation_tests.blood app/relation_roster.blood app/entry.blood app/index.blood
 "$B" --db "$S/db" test app --engine vm --timeout 180
 "$B" --db "$S/db" test app --engine native --release --timeout 180
 "$B" --db "$S/db" build kaspa.compact_header_index.main --release -o "$S/relations-index")
(cd "$S/probe";"$B" --db "$S/db-probe" build kaspa.compact_header_index.main --release -o "$S/relations-index-probe")
python3 "$H/privacy.py" "$B" "$S/normal" "$S/db-privacy"
if [ "$#" -eq 9 ];then
 OLD=$(realpath "$8");PARTIAL=$(realpath "$9")
else
 BLOOD="$B" RUSTC="$RC" "$F/verify.sh" "$P" "$O" "$C" "$R" "$ARCH" "$S/previous"
 OLD="$S/previous/previous/runtime";PARTIAL="$S/previous/runtime/compact-header-index-lab-reorder"
fi
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$H/verify_native.py" "$S/relations-index" "$S/relations-index-probe" "$H" "$C" "$F" "$ARCH" "$OLD" "$PARTIAL" "$S/runtime"
cmp "$S/runtime/verification.json" "$H/VERIFICATION.json"

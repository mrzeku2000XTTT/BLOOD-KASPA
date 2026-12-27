#!/usr/bin/env bash
# Offline only. Requires Linux user+network namespaces, Python 3, and verified local Blood toolchain.
set -euo pipefail
if [ "$#" -ne 3 ]; then echo "usage: BLOOD=/path/to/blood [RUSTC=/path/to/rustc] ./verify.sh /path/to/BLOOD-KASPA/blood-port /path/to/rusty-kaspa-v2.3.0 NEW_SCRATCH" >&2; exit 2; fi
H=$(cd "$(dirname "$0")" && pwd); P=$(realpath "$1"); R=$(realpath "$2"); S=$(realpath -m "$3"); B=$(realpath "${BLOOD:?provide an offline verified Blood 0.0.22}")
mkdir -m 700 "$S"; mkdir -m 700 "$S/tmp"; export TMPDIR="$S/tmp" PYTHONDONTWRITEBYTECODE=1 BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
(cd "$H"; sha256sum --check PACKAGE-SHA256.txt)
RC=(); if [ -n "${RUSTC:-}" ]; then RC+=("$(realpath "$RUSTC")"); fi
python3 "$H/reference_check.py" "$P" "$R" "$S/original" "${RC[@]}" | tee "$S/original.json"
python3 "$H/stage.py" "$P" "$S/normal"
python3 "$H/stage.py" "$P" "$S/probe" --crash-probe
(cd "$S/normal"; "$B" --db "$S/db-normal" check app; "$B" --db "$S/db-normal" lint app
 "$B" --db "$S/db-normal" test app --engine vm --timeout 180; "$B" --db "$S/db-normal" test app --engine native --release --timeout 180
 "$B" --db "$S/db-normal" build kaspa.diff_journal.main --release -o "$S/diff-lab") 2>&1 | tee "$S/blood.log"
(cd "$S/probe"; "$B" --db "$S/db-probe" build kaspa.diff_journal.main --release -o "$S/diff-probe")
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$H/process_check.py" "$S/diff-lab" "$S/diff-probe" "$P" "$S/process" --receipt "$S/receipt.json"

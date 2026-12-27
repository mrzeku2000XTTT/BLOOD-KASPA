#!/usr/bin/env bash
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)"; P="${1:?public blood-port source path}"; S="${2:?new private scratch directory}"; B="${BLOOD:?verified Blood 0.0.22}"
P="$(realpath "$P")"; B="$(realpath "$B")"; mkdir "$S"; S="$(realpath "$S")"
export BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
(cd "$P/script-budget-policy"; sha256sum --check SOURCE-SHA256.txt)
python3 "$P/script-budget-policy/stage.py" "$S/ws"
(cd "$S/ws"; sha256sum --check "$P/script-budget-policy/STAGED-SHA256.txt")
cp "$H/tests.blood" "$S/ws/budget/grok20_budget_joint_tests.blood"
cd "$S/ws"
R=(unshare --user --map-root-user --net --pid --fork --kill-child=KILL "$B" --db "$S/db")
"${R[@]}" check budget
"${R[@]}" lint budget
"${R[@]}" test budget --engine vm --timeout 240
"${R[@]}" test budget --engine native --release --timeout 240

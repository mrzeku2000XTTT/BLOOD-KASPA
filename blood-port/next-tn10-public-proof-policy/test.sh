#!/usr/bin/env bash
set -euo pipefail
h="$(cd "$(dirname "$0")" && pwd)"
w="$(mktemp -d "${TMPDIR:-/tmp}/tn10-public-proof-policy.XXXXXXXX")"
trap 'rm -rf -- "$w"' EXIT
mkdir "$w/tmp"
export TMPDIR="$w/tmp" PYTHONDONTWRITEBYTECODE=1 BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 BLOOD_PKG_CACHE="$w/cache"
python3 "$h/stage.py" "$w/ws"
cd "$w/ws"
"${BLOOD:-blood}" check policy
"${BLOOD:-blood}" lint policy
"${BLOOD:-blood}" test policy --engine vm --timeout 120
"${BLOOD:-blood}" test policy --engine native --release --timeout 120

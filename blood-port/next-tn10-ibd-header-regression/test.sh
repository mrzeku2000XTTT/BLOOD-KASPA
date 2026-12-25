#!/usr/bin/env bash
set -euo pipefail
h="$(cd "$(dirname "$0")" && pwd)"
b="${BLOOD:-blood}"
ref="${1:?usage: test.sh /path/to/pinned/reference [protoc]}"
protoc="${2:-protoc}"
pin=c16c92427456ffa402df16979c7903f4cba07f29e488170a935941d6b3753c3e
w="$(mktemp -d "${TMPDIR:-/tmp}/tn10-ibd-header-regression.XXXXXXXX")"
trap 'rm -rf -- "$w"' EXIT
mkdir "$w/tmp"
export TMPDIR="$w/tmp" PYTHONDONTWRITEBYTECODE=1 BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 BLOOD_PKG_CACHE="$w/cache"
python3 "$h/generate.py" "$ref" --protoc "$protoc"
python3 "$h/stage.py" "$w/ws" --capture-pin "$pin"
cd "$w/ws"
"$b" --version
"$b" check regression
"$b" lint regression
"$b" test regression --engine vm --timeout 120
"$b" test regression --engine native --release --timeout 120
cp "$h/forge-denial.blood" regression/forge.blood
if "$b" check regression >"$w/forge.log" 2>&1; then echo 'ERROR: cross-package forged header observation' >&2;exit 1;fi
cat "$w/forge.log"
test "$(grep -c 'rejected privacy_violation: priv struct literal' "$w/forge.log")" = 2
echo 'PASS two external-namespace compile-time privacy refusals'

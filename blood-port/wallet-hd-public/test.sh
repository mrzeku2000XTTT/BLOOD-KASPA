#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
base="$(mktemp -d "${TMPDIR:-/tmp}/blood-wallet-hd-public.XXXXXX")"
trap 'if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then rm -rf -- "$base";fi' EXIT
mkdir -p "$base/tmp"
export TMPDIR="$base/tmp" BLOOD_PKG_CACHE="$base/pkg-cache" BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
python3 "$here/generate.py" --check
python3 "$here/stage.py" "$base/ws"
(cd "$base/ws";
 "${BLOOD:-blood}" check hd
 "${BLOOD:-blood}" lint hd
 "${BLOOD:-blood}" test hd --engine vm -k 'vm ' --timeout 300
 "${BLOOD:-blood}" test hd --engine native --release --timeout 600
 "${BLOOD:-blood}" build kaspa.wallet_hd_public.main --release -o "$base/blood-wallet-hd-public")
"$here/privacy.sh" "$base/ws"
python3 "$here/verify_cli.py" "$base/blood-wallet-hd-public" "$base/cli-home"

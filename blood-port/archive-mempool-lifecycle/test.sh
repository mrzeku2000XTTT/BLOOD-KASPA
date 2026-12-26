#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; p="$here/.."
# Original public corpus fetched separately. Exact compressed prior fixture
# source is materialized, not a private wallet/transaction source.
python3 "$p/historical-indexed-state-replay/materialize.py"
python3 "$p/tn10-transaction-evidence/materialize.py"
python3 "$p/mempool-validation/materialize.py"
base="$(mktemp -d "${TMPDIR:-/tmp}/blood-archive-mempool-lifecycle.XXXXXX")"
trap 'if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then rm -rf -- "$base";fi' EXIT
mkdir "$base/tmp"
export TMPDIR="$base/tmp" BLOOD_PKG_CACHE="$base/pkg-cache" BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
python3 "$here/generate.py"
python3 "$here/stage.py" --stage "$base/ws"
cd "$base/ws"
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint mempool
"${BLOOD:-blood}" lint disk
"${BLOOD:-blood}" test mempool --engine native --release -k "native durable archive mempool lifecycle" --timeout 1200 --show-output
"$here/privacy.sh" "$base/ws"

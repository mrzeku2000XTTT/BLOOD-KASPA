#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)";p="$here/.."
python3 "$p/historical-indexed-state-replay/materialize.py"
python3 "$p/tn10-transaction-evidence/materialize.py"
python3 "$p/mempool-validation/materialize.py"
base="$(mktemp -d "${TMPDIR:-/tmp}/blood-archive-receiver.XXXXXX")"
trap 'if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then rm -rf -- "$base";fi' EXIT
mkdir "$base/tmp";export TMPDIR="$base/tmp" BLOOD_PKG_CACHE="$base/pkg-cache" BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
BLOOD="${BLOOD:-$(command -v blood)}";export BLOOD
python3 "$here/generate.py" --check
python3 "$here/stage.py" --stage "$base/ws"
(
 cd "$base/ws"
 wrap=(unshare --user --map-root-user --net --pid --fork --kill-child=KILL "$BLOOD" --db "$base/db")
 "${wrap[@]}" check mempool
 "${wrap[@]}" lint mempool
 "${wrap[@]}" test mempool --engine vm -k 'vm receiver'
 "${wrap[@]}" test mempool --engine native --release -k 'vm receiver' --timeout 120
 "${wrap[@]}" build kaspa.mempool_validation.main --release -o "$base/receiver"
)
unshare --user --map-root-user --net --pid --fork --kill-child=KILL "$here/privacy.sh" "$base/ws"
outer="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$here/verify_live.py" --exe "$base/receiver" --run-root "$base/run" --outer-namespace "$outer" --receipt "$base/native-receipt.json"
if [[ -n "${RECEIPT_OUT:-}" ]];then cp "$base/native-receipt.json" "$RECEIPT_OUT";fi

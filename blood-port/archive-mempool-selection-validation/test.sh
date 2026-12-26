#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)";p="$here/.."
python3 "$p/historical-indexed-state-replay/materialize.py"
python3 "$p/tn10-transaction-evidence/materialize.py"
python3 "$p/mempool-validation/materialize.py"
base="$(mktemp -d "${TMPDIR:-/tmp}/blood-archive-mempool-selection-validation.XXXXXX")"
trap 'if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then rm -rf -- "$base";fi' EXIT
mkdir "$base/tmp";export TMPDIR="$base/tmp" BLOOD_PKG_CACHE="$base/pkg-cache" BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
BLOOD="${BLOOD:-$(command -v blood)}";export BLOOD
if [[ "${RERUN_RUST:-0}" == 1 ]];then
 unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$here/generate.py" --check --rerun-rust
else
 python3 "$here/generate.py" --check
fi
python3 "$here/stage.py" --stage "$base/ws"
(
 cd "$base/ws"
 wrap=(unshare --user --map-root-user --net --pid --fork --kill-child=KILL "$BLOOD" --db "$base/db")
 "${wrap[@]}" check mempool
 "${wrap[@]}" lint mempool
 "${wrap[@]}" test mempool --engine vm -k 'vm original selection validation retry'
 "${wrap[@]}" test mempool --engine native --release -k 'selection validation retry' --timeout 180
)
unshare --user --map-root-user --net --pid --fork --kill-child=KILL "$here/privacy.sh" "$base/ws"

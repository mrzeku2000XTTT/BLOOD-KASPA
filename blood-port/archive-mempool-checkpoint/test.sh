#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)";p="$here/.."
python3 "$p/historical-indexed-state-replay/materialize.py"
python3 "$p/tn10-transaction-evidence/materialize.py"
python3 "$p/mempool-validation/materialize.py"
base="$(mktemp -d "${TMPDIR:-/tmp}/blood-archive-mempool-checkpoint.XXXXXX")"
trap 'if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then rm -rf -- "$base";fi' EXIT
mkdir "$base/tmp" "$base/process"
export TMPDIR="$base/tmp" BLOOD_PKG_CACHE="$base/pkg-cache" BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
python3 "$here/generate.py"
python3 "$here/stage.py" --stage "$base/ws"
(cd "$base/ws"; "${BLOOD:-blood}" check; "${BLOOD:-blood}" lint mempool; "${BLOOD:-blood}" lint disk
 "${BLOOD:-blood}" test mempool --engine native --release -k "native immutable archive mempool candidate checkpoint" --timeout 1200 --show-output)
"$here/privacy.sh" "$base/ws"
python3 "$here/stage_driver.py" --stage "$base/driver"
(cd "$base/driver"; "${BLOOD:-blood}" check mempool; "${BLOOD:-blood}" lint mempool
 "${BLOOD:-blood}" build kaspa.mempool_validation.main --release -o "$base/lab")
outer="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$here/verify_restart.py" "$base/lab" "$base/process" "$outer"

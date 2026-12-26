#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; p="$here/.."
# Public corpus is documented as a prerequisite. Materialization is only
# required for prior source-locked compressed archival fixtures.
python3 "$p/historical-indexed-state-replay/materialize.py"
python3 "$p/tn10-transaction-evidence/materialize.py"
python3 "$p/mempool-validation/materialize.py"
base="$(mktemp -d "${TMPDIR:-/tmp}/blood-mempool-readonly-rpc.XXXXXX")"
trap 'if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then rm -rf -- "$base";fi' EXIT
mkdir -p "$base/tmp" "$base/live" "$base/archive"
export TMPDIR="$base/tmp" BLOOD_PKG_CACHE="$base/pkg-cache" BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
PROTOC="${PROTOC:-$(command -v protoc || command -v vtkprotoc-pv5.13)}"
python3 "$here/generate_rpc.py" --protoc "$PROTOC"
python3 "$here/generate_archive.py" --protoc "$PROTOC"
python3 "$here/stage.py" --stage "$base/ws"
(cd "$base/ws"; "${BLOOD:-blood}" check wallet-index-rpc; "${BLOOD:-blood}" lint wallet-index-rpc
 "${BLOOD:-blood}" test wallet-index-rpc --engine vm -k "vm official mempool flags" -k "vm exact official mempool error-only" -k "vm bounded malformed mempool" --timeout 180
 "${BLOOD:-blood}" test wallet-index-rpc --engine native --release --timeout 300
 "${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$base/node")
python3 "$here/stage_archive.py" --stage "$base/archive"
(cd "$base/archive"; "${BLOOD:-blood}" check; "${BLOOD:-blood}" lint mempool; "${BLOOD:-blood}" lint rpc
 "${BLOOD:-blood}" test rpc --engine native --release -k "native exact structural RpcMempoolEntry" --timeout 600)
"$here/privacy.sh" "$base/archive"
outer="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$here/verify_live.py" "$base/node" "$outer" "$base/live" "$PROTOC"

#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)";p="$here/.."
base="$(mktemp -d "${TMPDIR:-/tmp}/blood-wallet-index-rpc.XXXXXX")"
trap 'if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then rm -rf -- "$base";fi' EXIT
mkdir -p "$base/tmp" "$base/archive" "$base/live"
export TMPDIR="$base/tmp" BLOOD_PKG_CACHE="$base/pkg-cache" BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
PROTOC="${PROTOC:-$(command -v protoc || command -v vtkprotoc-pv5.13)}"
python3 "$here/generate_rpc.py" --check --protoc "$PROTOC"
python3 "$here/stage.py" --stage "$base/ws"
cd "$base/ws"
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint wallet-index-rpc
"${BLOOD:-blood}" lint dual
"${BLOOD:-blood}" test wallet-index-rpc --engine vm --timeout 180
"${BLOOD:-blood}" test wallet-index-rpc --engine native --release --timeout 300
"${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$base/blood-wallet-index-node"
TMPDIR="$base/archive" python3 "$here/stage_archive.py" | tee "$base/archive-stage.log"
archive="$(sed -n 's/^Archive address index workspace: //p' "$base/archive-stage.log")"
provision="$(sed -n 's/^Archive address index provision: //p' "$base/archive-stage.log")"
[[ "$archive" == "$base/archive"/blood-wallet-file.*/blood-tn10-native-node.* && -d "$archive" ]]
[[ "$provision" == "$base/archive"/blood-wallet-file.*/archive-test-provision && -x "$provision" ]]
(cd "$archive"; "${BLOOD:-blood}" check archive-index; "${BLOOD:-blood}" lint archive-index
 "${BLOOD:-blood}" test archive-index --engine vm -k 'vm ' --timeout 180
 "${BLOOD:-blood}" test archive-index --engine native --release --timeout 600
 "${BLOOD:-blood}" build kaspa.archive_address_index.main --release -o "$base/blood-archive-address-index")
"$here/privacy.sh" current "$base/ws"
"$here/privacy.sh" archive "$archive"
outer="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$here/verify_live.py" "$base/blood-wallet-index-node" "$base/blood-archive-address-index" "$provision" "$outer" "$base/live" "$PROTOC"

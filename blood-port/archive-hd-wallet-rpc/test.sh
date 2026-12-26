#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)";p="$here/.."
base="$(mktemp -d "${TMPDIR:-/tmp}/blood-archive-hd-wallet-rpc.XXXXXX")"
trap 'if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then rm -rf -- "$base";fi' EXIT
mkdir -p "$base/tmp" "$base/archive" "$base/live" "$base/prior-live"
export TMPDIR="$base/tmp" BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
PROTOC="${PROTOC:-$(command -v protoc || command -v vtkprotoc-pv5.13)}"
python3 "$here/generate.py" --check --protoc "$PROTOC"
# Exact original archive stage and small public targeted fixture provisioner;
# no expensive new full 5000-source proof replay.
TMPDIR="$base/archive" python3 "$p/tn10-wallet-index-rpc/stage_archive.py" | tee "$base/archive-stage.log"
w="$(sed -n 's/^Archive address index workspace: //p' "$base/archive-stage.log")"
provision="$(sed -n 's/^Archive address index provision: //p' "$base/archive-stage.log")"
[[ "$w" == "$base/archive"/blood-wallet-file.*/blood-tn10-native-node.* && -d "$w" ]]
[[ "$provision" == "$base/archive"/blood-wallet-file.*/archive-test-provision && -x "$provision" ]]
printf '%s  %s\n' 366b4b0400a7c0cf65a08adff232aba0f8ad853ab0739ec19fb495b3e09986d4 "$p/archive-wallet-rpc/stage.py" | sha256sum --check --status
python3 "$p/archive-wallet-rpc/stage.py" "$w"
python3 "$here/stage.py" "$w"
(cd "$w"; export BLOOD_PKG_CACHE="$base/pkg-cache"
 "${BLOOD:-blood}" check archive-index
 "${BLOOD:-blood}" lint archive-index
 "${BLOOD:-blood}" test archive-index --engine vm -k 'vm archive' --timeout 180
 "${BLOOD:-blood}" test archive-index --engine native --release -k 'archive hd' -k 'archive rpc' --timeout 600
 "${BLOOD:-blood}" build kaspa.archive_address_index.main --release -o "$base/blood-archive-hd-wallet-rpc")
"$here/privacy.sh" "$w"
outer="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$here/verify_live.py" "$base/blood-archive-hd-wallet-rpc" "$provision" "$outer" "$base/live" "$PROTOC"
# Existing custom archive clients and current-route refusal must remain
# exactly compatible. Actual old independent live suite against new binary.
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$p/archive-wallet-rpc/verify_live.py" "$base/blood-archive-hd-wallet-rpc" "$provision" "$outer" "$base/prior-live" "$PROTOC"

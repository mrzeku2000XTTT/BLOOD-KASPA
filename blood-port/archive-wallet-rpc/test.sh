#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)";p="$here/.."
base="$(mktemp -d "${TMPDIR:-/tmp}/blood-archival-wallet-rpc.XXXXXX")"
trap 'if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then rm -rf -- "$base";fi' EXIT
mkdir -p "$base/tmp" "$base/archive" "$base/live"
export TMPDIR="$base/tmp" BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
PROTOC="${PROTOC:-$(command -v protoc || command -v vtkprotoc-pv5.13)}"
python3 "$here/generate.py" --check --protoc "$PROTOC"
# Rebuild the independent original fixture provisioner and exact sealed
# previous archival index source; do not rebuild the full 5000-row proof.
printf '%s  %s\n' c6e05977b86f9369b08fa2e8d2ba1d0863d7ddfb3d3660b3e5adca0a68fb3f0b "$p/tn10-wallet-index-rpc/stage_archive.py" | sha256sum --check --status
TMPDIR="$base/archive" python3 "$p/tn10-wallet-index-rpc/stage_archive.py" | tee "$base/archive-stage.log"
w="$(sed -n 's/^Archive address index workspace: //p' "$base/archive-stage.log")"
provision="$(sed -n 's/^Archive address index provision: //p' "$base/archive-stage.log")"
[[ "$w" == "$base/archive"/blood-wallet-file.*/blood-tn10-native-node.* && -d "$w" ]]
[[ "$provision" == "$base/archive"/blood-wallet-file.*/archive-test-provision && -x "$provision" ]]
python3 "$here/stage.py" "$w"
(cd "$w"; export BLOOD_PKG_CACHE="$base/pkg-cache"
 "${BLOOD:-blood}" check archive-index
 "${BLOOD:-blood}" lint archive-index
 "${BLOOD:-blood}" test archive-index --engine vm -k 'vm archive rpc' --timeout 180
 "${BLOOD:-blood}" test archive-index --engine native --release -k 'archive rpc' --timeout 600
 "${BLOOD:-blood}" build kaspa.archive_address_index.main --release -o "$base/archive-wallet-rpc")
"$here/privacy.sh" "$w"
outer="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$here/verify_live.py" "$base/archive-wallet-rpc" "$provision" "$outer" "$base/live" "$PROTOC"

#!/usr/bin/env bash
# Source and native local-only verification; no public network or state writer.
set -euo pipefail
h="$(cd "$(dirname "$0")" && pwd)"
: "${VERIFIED_TRUSTED_STAGE:?Frozen combined native trusted diagnostic stage required}"
: "${OFFICIAL_REFERENCE_BIN:?Checksum-pinned official v2.3.0 reference required}"
: "${CAPTURE24_LATEST:?Verified latest archival acquisition generation required}"
src="${HYDRATED_SOURCE:-$(cd "$h/../.." && pwd)}"
w="$(mktemp -d "${TMPDIR:-/tmp}/tn10-header-progression.XXXXXXXX")"
trap 'rm -rf -- "$w"' EXIT
mkdir "$w/tmp"
export TMPDIR="$w/tmp" PYTHONDONTWRITEBYTECODE=1 BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 BLOOD_PKG_CACHE="$w/cache"
python3 "$h/overlay.py" "$VERIFIED_TRUSTED_STAGE" "$w/ws" > "$w/source-ledger.json"
(cd "$w/ws";"${BLOOD:-blood}" check native-acquire;"${BLOOD:-blood}" lint native-acquire;"${BLOOD:-blood}" check native-node;"${BLOOD:-blood}" lint native-node;"${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$w/node")
outer="$(readlink /proc/self/ns/net)"
protoc="${PROTOC:-$(command -v protoc || command -v vtkprotoc-pv5.13)}"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$h/verify_reference.py" "$src" "$w/node" "$OFFICIAL_REFERENCE_BIN" "$CAPTURE24_LATEST" "$w/reference" "$w/reference-receipt.json" --outer "$outer" --protoc "$protoc"
python3 "$h/verify_archive_range.py" "$src" "$w/node" "$CAPTURE24_LATEST" "$w/archive" "$w/archive-receipt.json"
cat "$w/source-ledger.json" "$w/reference-receipt.json" "$w/archive-receipt.json"

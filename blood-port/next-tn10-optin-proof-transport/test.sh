#!/usr/bin/env bash
# Required paths are reviewed, already verified offline artifacts.
set -euo pipefail
h="$(cd "$(dirname "$0")" && pwd)"
: "${VERIFIED_LOOPBACK_STAGE:?Frozen native combined loopback source stage required}"
: "${OFFICIAL_REFERENCE_BIN:?Checksum-pinned official v2.3.0 reference required}"
: "${SYNTHETIC_FIXTURE_BIN:?Separate test-only isolated alias fixture executable required}"
: "${CAPTURE24_OLD:?Verified historical local generation required}"
: "${CAPTURE24_LATEST:?Verified latest archival acquisition generation required}"
src="${HYDRATED_SOURCE:-$(cd "$h/../.." && pwd)}"
w="$(mktemp -d "${TMPDIR:-/tmp}/tn10-optin-native.XXXXXXXX")"
trap 'rm -rf -- "$w"' EXIT
mkdir "$w/tmp"
export TMPDIR="$w/tmp" PYTHONDONTWRITEBYTECODE=1 BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 BLOOD_PKG_CACHE="$w/cache"
python3 "$h/overlay.py" "$VERIFIED_LOOPBACK_STAGE" "$w/ws" > "$w/source-ledger.json"
(cd "$w/ws";"${BLOOD:-blood}" check native-acquire;"${BLOOD:-blood}" lint native-acquire;"${BLOOD:-blood}" check native-node;"${BLOOD:-blood}" lint native-node;"${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$w/node")
outer="$(readlink /proc/self/ns/net)"
protoc="${PROTOC:-$(command -v protoc || command -v vtkprotoc-pv5.13)}"
# Genuine pinned official node at the controlled local /32 only.
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$h/verify_reference.py" "$src" "$w/node" "$OFFICIAL_REFERENCE_BIN" "$CAPTURE24_LATEST" "$w/reference" "$w/reference-receipt.json" --outer "$outer" --protoc "$protoc"
# Prior unchanged literal-loopback path against fresh official node.
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$h/../next-tn10-native-loopback-proof-client/verify_reference_node.py" "$src" "$w/node" "$OFFICIAL_REFERENCE_BIN" "$CAPTURE24_LATEST" "$w/loopback" "$w/loopback-receipt.json" --outer "$outer" --protoc "$protoc"
# Independent isolated hostile/refusal cases from the profile worker.
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$h/../next-tn10-public-proof-transport-regression/verify.py" "$w/node" "$SYNTHETIC_FIXTURE_BIN" "$src" "$CAPTURE24_OLD" "$CAPTURE24_LATEST" "$w/regression" "$w/regression-receipt.json" --outer "$outer" --protoc "$protoc" --fixture-command serve-synthetic-fixture
cat "$w/source-ledger.json" "$w/reference-receipt.json" "$w/loopback-receipt.json" "$w/regression-receipt.json"

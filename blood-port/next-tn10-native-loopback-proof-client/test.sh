#!/usr/bin/env bash
# Only explicit, source-pinned local stages. No external network traffic.
set -euo pipefail
h="$(cd "$(dirname "$0")" && pwd)"
: "${COMBINED_BASE_STAGE:?Verified complete proof/DAG/transaction/commit stage required}"
: "${TRANSPORT_STAGE:?Verified standalone transport source stage required}"
: "${FIXTURE_SERVER_BIN:?Separately built verified native proof fixture server required}"
: "${CAPTURE24_OLD:?Actual previously verified earlier capture24 generation required}"
: "${CAPTURE24_LATEST:?Actual previously verified latest capture24 generation required}"
src="${HYDRATED_SOURCE:-$(cd "$h/../.." && pwd)}"
w="$(mktemp -d "${TMPDIR:-/tmp}/tn10-native-loopback-proof.XXXXXXXX")"
trap 'rm -rf -- "$w"' EXIT
mkdir "$w/tmp"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1 TMPDIR="$w/tmp" BLOOD_PKG_CACHE="$w/cache"
python3 "$h/overlay.py" "$COMBINED_BASE_STAGE" "$TRANSPORT_STAGE" "$w/ws" > "$w/source-ledger.json"
(cd "$w/ws";"${BLOOD:-blood}" check native-acquire;"${BLOOD:-blood}" lint native-acquire;"${BLOOD:-blood}" check native-node;"${BLOOD:-blood}" lint native-node;"${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$w/node")
outer="$(readlink /proc/self/ns/net)"
protoc="${PROTOC:-$(command -v protoc || command -v vtkprotoc-pv5.13)}"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$h/../next-tn10-loopback-authority-regression/verify.py" "$w/node" "$FIXTURE_SERVER_BIN" "$src" "$CAPTURE24_OLD" "$CAPTURE24_LATEST" "$w/regression" "$w/receipt.json" --outer "$outer" --protoc "$protoc" --delayed
cat "$w/source-ledger.json" "$w/receipt.json"

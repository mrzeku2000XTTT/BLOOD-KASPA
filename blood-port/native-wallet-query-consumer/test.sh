#!/usr/bin/env bash
set -euo pipefail
: "${BLOOD:?}" "${QUERY_STAGE:?}" "${RUST_CHECKOUT:?}"
: "${OLD_PREFIX:?}" "${NEW_PREFIX:?}" "${TN10_PREFIX:?}" "${WALLET_MANIFEST:?}" "${QUERY_RECEIPT:?}"
h="$(cd "$(dirname "$0")" && pwd)"
s="$(mktemp -d "${TMPDIR:-/tmp}/wallet-query-consume.XXXXXX")"
echo "Fresh wallet receipt-query consumer owner-only stage: $s"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 TMPDIR="$s" BLOOD_PKG_CACHE="$s/pkg-cache" QUERY_DB="$s/db"
PROTOC="${PROTOC:-$(command -v protoc)}"
python3 "$h/stage.py" "$QUERY_STAGE" "$RUST_CHECKOUT" "$s/ws"
cd "$s/ws"
"$BLOOD" --db "$QUERY_DB" check
"$BLOOD" --db "$QUERY_DB" lint wallet-cli
"$BLOOD" --db "$QUERY_DB" test wallet-cli --engine vm -k 'vm ' --timeout 180
"$BLOOD" --db "$QUERY_DB" test wallet-cli --engine native --release --timeout 180
"$BLOOD" --db "$QUERY_DB" build kaspa.wallet_cli.main --release -o "$s/blood-wallet-query-consume"
python3 "$h/verify_cli.py" "$s/blood-wallet-query-consume" "$OLD_PREFIX" "$NEW_PREFIX" "$TN10_PREFIX" "$WALLET_MANIFEST" "$QUERY_RECEIPT" "$RUST_CHECKOUT/rpc/grpc/core/proto/rpc.proto" "$PROTOC"
"$h/probes.sh"

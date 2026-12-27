#!/usr/bin/env bash
set -euo pipefail
: "${BLOOD:?}" "${RECONCILE_STAGE:?}" "${NODE_CHECKOUT:?}" "${RUST_CHECKOUT:?}"
: "${OLD_PREFIX:?}" "${NEW_PREFIX:?}" "${TN10_PREFIX:?}" "${WALLET_MANIFEST:?}" "${EVENT_RECEIPT:?}" "${ARCHIVE_RECEIPT:?}" "${RECONCILE_RECEIPT:?}"
h="$(cd "$(dirname "$0")" && pwd)"
s="$(mktemp -d "${TMPDIR:-/tmp}/wallet-notify-export.XXXXXX")"
echo "Fresh wallet-export source stage: $s"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 TMPDIR="$s" BLOOD_PKG_CACHE="$s/pkg-cache" VERIFY_DB="$s/db"
PROTOC="${PROTOC:-$(command -v protoc)}"
# Supply the exact original checked-out schema; stage.py independently
# checks its pinned git-object SHA and the CLI verifies the file SHA.
python3 "$h/stage.py" "$RECONCILE_STAGE" "$NODE_CHECKOUT" "$RUST_CHECKOUT" "$s/ws"
cd "$s/ws"
"$BLOOD" --db "$VERIFY_DB" check
"$BLOOD" --db "$VERIFY_DB" lint wallet-cli
"$BLOOD" --db "$VERIFY_DB" test wallet-cli --engine vm -k 'vm ' --timeout 180
"$BLOOD" --db "$VERIFY_DB" test wallet-cli --engine native --release --timeout 180
"$BLOOD" --db "$VERIFY_DB" build kaspa.wallet_cli.main --release -o "$s/blood-wallet-export"
python3 "$h/verify_cli.py" "$s/blood-wallet-export" "$OLD_PREFIX" "$NEW_PREFIX" "$TN10_PREFIX" "$WALLET_MANIFEST" "$EVENT_RECEIPT" "$ARCHIVE_RECEIPT" "$RUST_CHECKOUT/rpc/grpc/core/proto/rpc.proto" "$PROTOC" "$RECONCILE_RECEIPT"
"$h/probes.sh"

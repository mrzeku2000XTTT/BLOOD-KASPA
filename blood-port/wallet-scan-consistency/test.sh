#!/usr/bin/env bash
set -euo pipefail
: "${NODE_CHECKOUT:?}" "${RUST_CHECKOUT:?}" "${BLOOD:?}" "${REDUCER_SOURCE:?}" "${BRIDGE_SOURCE:?}" "${ARCHIVE_RECEIPT:?}" "${EVENT_RECEIPT:?}"
h="$(cd "$(dirname "$0")" && pwd)"
python3 "$BRIDGE_SOURCE/generate_fixture.py" "$ARCHIVE_RECEIPT" "$EVENT_RECEIPT" --check
s="$(mktemp -d "${TMPDIR:-/tmp}/wallet-scan-consistency.XXXXXX")"
echo "Small scan-overlap workspace: $s"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 TMPDIR="$s"
python3 "$h/stage.py" "$NODE_CHECKOUT" "$RUST_CHECKOUT" "$REDUCER_SOURCE" "$BRIDGE_SOURCE" "$s/ws"
cd "$s/ws"
"$BLOOD" --db "$s/db" check
"$BLOOD" --db "$s/db" lint reducer
"$BLOOD" --db "$s/db" lint bridge
"$BLOOD" --db "$s/db" test reducer --engine vm --timeout 120
"$BLOOD" --db "$s/db" test reducer --engine native --release --timeout 120
"$BLOOD" --db "$s/db" test bridge --engine vm --timeout 120
"$BLOOD" --db "$s/db" test bridge --engine native --release --timeout 120

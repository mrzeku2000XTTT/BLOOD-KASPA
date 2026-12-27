#!/usr/bin/env bash
set -euo pipefail
: "${NODE_CHECKOUT:?}" "${RUST_CHECKOUT:?}" "${BLOOD:?}"
h="$(cd "$(dirname "$0")" && pwd)"
s="$(mktemp -d "${TMPDIR:-/tmp}/wallet-notify-reducer.XXXXXX")"
echo "Small source-only workspace: $s"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 TMPDIR="$s"
python3 "$h/stage.py" "$NODE_CHECKOUT" "$RUST_CHECKOUT" "$s/ws"
cd "$s/ws"
"$BLOOD" --db "$s/db" check
"$BLOOD" --db "$s/db" lint reducer
"$BLOOD" --db "$s/db" test reducer --engine vm --timeout 120
"$BLOOD" --db "$s/db" test reducer --engine native --release --timeout 120

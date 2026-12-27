#!/usr/bin/env bash
set -euo pipefail
: "${BLOOD:?}" "${PRIOR_STAGE:?}" "${RUST_CHECKOUT:?}"
h="$(cd "$(dirname "$0")" && pwd)"
s="$(mktemp -d "${TMPDIR:-/tmp}/wallet-compound-codec.XXXXXX")"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 TMPDIR="$s" BLOOD_PKG_CACHE="$s/pkg-cache"
python3 "$h/stage_codec.py" "$PRIOR_STAGE" "$RUST_CHECKOUT" "$s/ws"
cd "$s/ws"
"$BLOOD" --db "$s/db" check
"$BLOOD" --db "$s/db" lint txcodec
"$BLOOD" --db "$s/db" lint body
"$BLOOD" --db "$s/db" test txcodec --engine vm -k 'vm ' --timeout 90
"$BLOOD" --db "$s/db" test txcodec --engine native --release --timeout 90
"$BLOOD" --db "$s/db" test body --engine vm -k 'vm ' --timeout 90
"$BLOOD" --db "$s/db" test body --engine native --release --timeout 90

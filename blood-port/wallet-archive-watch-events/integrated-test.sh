#!/usr/bin/env bash
# New temp dir, public pinned checkouts supplied by caller. Never modify either checkout.
set -euo pipefail
: "${BLOOD:?path to Blood 0.0.22}" "${NODE_CHECKOUT:?BLOOD-KASPA Git checkout}" "${RUST_CHECKOUT:?Rusty Kaspa git checkout}"
src="$(cd "$(dirname "$0")" && pwd)"
base="$(mktemp -d "${TMPDIR:-/tmp}/wallet-events-integrated.XXXXXX")"
echo "Temporary source and logs: $base"
export TMPDIR="$base" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
mkdir -p "$base/reference"
export WALLET_ITERATOR_REAL_BLOOD="$BLOOD" WALLET_ITERATOR_DB="$base/blood-db"
cat >"$base/compiler" <<'WRAP'
#!/bin/sh
exec "$WALLET_ITERATOR_REAL_BLOOD" --db "$WALLET_ITERATOR_DB" "$@"
WRAP
chmod +x "$base/compiler"; export BLOOD="$base/compiler"
# Reference material only; never a runtime Rust dependency.
git -C "$NODE_CHECKOUT" archive e92799b88f240d2413a6d310ac3ae37d7d09b0a5 | tar -x -C "$base/reference"
git -C "$RUST_CHECKOUT" archive 2607c4629fe3eddad4e957247c6955358fc96e04 wallet/core/src crypto/txscript/src consensus/core/src testing/integration/testdata | tar -x --skip-old-files -C "$base/reference"
# Blood-only mirror's address source in the public tree is canonical under core-workspace.
cp "$base/reference/blood-port/core-workspace/address/address.blood" "$base/reference/blood-port/wallet/address.blood"
# Private, destination-only staging hook; upstream test driver still runs through its real native process CLI.
python3 - "$base/reference/blood-port/wallet-readonly-cli/test.sh" "$src" <<'PY'
from pathlib import Path
import sys,shlex
p=Path(sys.argv[1]);s=p.read_text();h=Path(sys.argv[2])
pos=s.index('"'+chr(36)+'{BLOOD:-blood}" check')
s=s[:pos]+'python3 '+shlex.quote(str(h/'activate.py'))+' "$scratch/wallet-cli"\n'+s[pos:]
needle='mkdir probe'
pos=s.index(needle)
s=s[:pos]+'python3 '+shlex.quote(str(h/'smoke.py'))+' "$base/blood-wallet-readonly" "$base/archive-test-provision" "$base" "$here/fixture-manifest.json" "$p/historical-indexed-state-replay/source-receipt.json"\n'+s[pos:]
p.write_text(s)
PY
chmod +x "$base/reference/blood-port/tn10-native-node/test.sh"
KEEP_WALLET_WORKSPACE=1 bash "$base/reference/blood-port/wallet-readonly-cli/test.sh"

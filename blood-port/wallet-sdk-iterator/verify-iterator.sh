#!/usr/bin/env bash
set -euo pipefail
: "${NODE_CHECKOUT:?BLOOD-KASPA Git checkout}" "${BLOOD:?path to Blood 0.0.22}"
here="$(cd "$(dirname "$0")" && pwd)"
b="$(mktemp -d "${TMPDIR:-/tmp}/kaspa-wallet-intake.XXXXXX")"
echo "Temporary checks: $b"
mkdir -p "$b/ws/utxo"
cp -R "$here/iterator" "$b/ws/iterator"
ref=af165877c1a14147f301f0ef1d7136371c74806b
for n in state package; do
    git -C "$NODE_CHECKOUT" show "$ref:blood-port/utxo-state/$n.blood" > "$b/ws/utxo/$n.blood"
done
printf 'Workspace{members:["utxo","iterator"],toolchain:"0.0.22"}\n' >"$b/ws/workspace.blood"
python3 "$here/generate_vectors.py" --check
export BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
cd "$b/ws"
"$BLOOD" --db "$b/db" check
"$BLOOD" --db "$b/db" lint iterator
"$BLOOD" --db "$b/db" test iterator --engine vm --timeout 90
"$BLOOD" --db "$b/db" test iterator --engine native --release --timeout 90

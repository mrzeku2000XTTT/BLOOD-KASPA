#!/usr/bin/env bash
# Fresh source-only stage; preserve private test workspace and never dial public peers.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
reference="$(realpath "${1:?exact Rusty Kaspa v2.3.0 reference directory required}")"
scratch="${2:?new private scratch directory required}"
mkdir "$scratch"; scratch="$(realpath "$scratch")"
BLOOD="$(realpath "${BLOOD:-$(command -v blood)}")"
PROTOC="$(realpath "${PROTOC:-$(command -v protoc)}")"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
python3 "$here/../cli-replay/test_fetch_public_corpus.py"
python3 "$here/../cli-replay/fetch_public_corpus.py" --reference "$reference"
python3 "$here/stage.py" --stage "$scratch/ws"
cd "$scratch/ws"
"$BLOOD" --db "$scratch/db" check
"$BLOOD" --db "$scratch/db" lint native-node
"$BLOOD" --db "$scratch/db" lint dual
"$BLOOD" --db "$scratch/db" test dual --engine vm -k 'configured service port pairs' --timeout 180
"$BLOOD" --db "$scratch/db" test dual --engine native --release -k 'configured service port pairs' --timeout 240
"$BLOOD" --db "$scratch/db" build kaspa.tn10_native_node.main --release -o "$scratch/reader"
python3 "$here/privacy.py" "$scratch/ws" "$BLOOD" "$scratch/db"
mkdir "$scratch/runtime"
outer="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$here/../tn10-unified-native-node/verify_acquire.py" "$scratch/reader" "$scratch/runtime"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$here/verify.py" "$scratch/reader" "$scratch/runtime" "$PROTOC" "$outer" "$scratch/configured-receipt.json"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$here/../tn10-unified-native-node/verify_loopback.py" "$scratch/reader" "$scratch/runtime" "$PROTOC" "$outer" "$scratch/legacy-receipt.json"
sha256sum "$scratch/reader"

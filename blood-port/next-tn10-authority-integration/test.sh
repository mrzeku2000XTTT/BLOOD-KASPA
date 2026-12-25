#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
: "${HYDRATED_SOURCE:?Provide a private source copy with the exact pinned official public source files}"
: "${RUSTC:?Provide pinned local Rust compiler for terminal guard oracle}"
tmp="$(mktemp -d /tmp/tn10-proof-terminal.XXXXXX)"
echo "Private scratch: $tmp"
mkdir "$tmp/ws" "$tmp/tmp"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1 TMPDIR="$tmp/tmp" BLOOD_PKG_CACHE="$tmp/cache"
python3 "$here/stage.py" "$HYDRATED_SOURCE" "$tmp/ws"
python3 "$here/fixture.py" "$HYDRATED_SOURCE" "$tmp/ws" "$tmp/actual-genesis-proof.bin"
python3 "$here/rust_reference.py" "$HYDRATED_SOURCE" "$tmp" "$RUSTC"
(cd "$tmp/ws"; "${BLOOD:-blood}" check native-acquire
 "${BLOOD:-blood}" test native-acquire --engine vm -k 'vm terminal' --timeout 180
 "${BLOOD:-blood}" test native-acquire --engine vm -k 'vm actual historical proof' --timeout 180
 "${BLOOD:-blood}" test native-acquire --engine native --release -k 'vm terminal' --timeout 360
 "${BLOOD:-blood}" test native-acquire --engine native --release -k 'vm actual historical proof' --timeout 360
 "${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$tmp/node")
if [[ -n "${CAPTURE24_WORKSPACE:-}" ]];then
 # The checker reads the already generated store only. No control writes
 # touch that store; use a private copy nevertheless.
 cp -a "$CAPTURE24_WORKSPACE" "$tmp/capture24"
else
 mkdir "$tmp/capture24"
 python3 "$HYDRATED_SOURCE/blood-port/tn10-unified-capture24-runtime/verify.py" "$tmp/node" "$tmp/capture24"
fi
python3 "$here/verify_cli.py" "$tmp/node" "$HYDRATED_SOURCE" "$tmp/capture24" "$tmp/actual-genesis-proof.bin" "$tmp/receipt.json"
if [[ -n "${OUTPUT_RECEIPT:-}" ]];then cp "$tmp/receipt.json" "$OUTPUT_RECEIPT";fi

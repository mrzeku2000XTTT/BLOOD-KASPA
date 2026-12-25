#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
: "${REFERENCE_ZIP:?Provide independently verified local official Rusty Kaspa v2.3.0 Linux release ZIP}"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-unified-genesis-ibd.XXXXXX")"
echo "Actual known-genesis IBD no-op native stage: $scratch"
if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then trap 'rm -rf -- "$scratch"' EXIT;fi
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$scratch/tmp";export TMPDIR="$scratch/tmp" BLOOD_PKG_CACHE="$scratch/pkg-cache"
python3 "$here/stage.py" --stage "$scratch/ws"
cd "$scratch/ws"
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint native-node
"${BLOOD:-blood}" lint proof-reference
"${BLOOD:-blood}" test native-node --engine vm -k 'vm known genesis IBD retains' --timeout 180
"${BLOOD:-blood}" test proof-reference --engine vm -k 'vm actual genesis shape' --timeout 180
"${BLOOD:-blood}" test native-node --engine native --release -k 'vm known genesis IBD retains' --timeout 360
"${BLOOD:-blood}" test proof-reference --engine native --release -k 'vm actual genesis shape' --timeout 360
"${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$scratch/genesis-ibd"
python3 "$here/privacy.py" "$scratch/ws"
if [[ -z "${CAPTURE24_WORKSPACE:-}" ]];then
 CAPTURE24_WORKSPACE="$scratch/capture24";python3 "$here/../tn10-unified-capture24-runtime/verify.py" "$scratch/genesis-ibd" "$CAPTURE24_WORKSPACE"
fi
python3 - "$here" "$REFERENCE_ZIP" "$scratch/kaspad" <<'PY'
from pathlib import Path
import sys,importlib.util
p=Path(sys.argv[1]).parent/'peer-rust-reference-loopback'
sys.path.insert(0,str(p));s=importlib.util.spec_from_file_location('reference',p/'verify_mixed.py');m=importlib.util.module_from_spec(s);sys.modules[s.name]=m;s.loader.exec_module(m)
m.extract(Path(sys.argv[2]).resolve(strict=True),Path(sys.argv[3]))
PY
PROTOC="${PROTOC:-$(command -v protoc || command -v vtkprotoc-pv5.13)}";outer="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$here/verify_live.py" --binary "$scratch/genesis-ibd" --reference-bin "$scratch/kaspad" --workspace "$scratch/live" --capture24 "$CAPTURE24_WORKSPACE" --receipt "$scratch/live-receipt.json" --protoc "$PROTOC" --outer-namespace "$outer"
sha256sum "$scratch/genesis-ibd"
if [[ -n "${OUTPUT_BIN:-}" ]];then cp "$scratch/genesis-ibd" "$OUTPUT_BIN";fi
if [[ -n "${OUTPUT_RECEIPT:-}" ]];then cp "$scratch/live-receipt.json" "$OUTPUT_RECEIPT";fi

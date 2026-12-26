#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-unified-compact.XXXXXX")"
echo "Latest unified compact production source stage: $scratch"
if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then trap 'rm -rf -- "$scratch"' EXIT;fi
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$scratch/tmp";export TMPDIR="$scratch/tmp" BLOOD_PKG_CACHE="$scratch/pkg-cache"
python3 "$here/stage.py" --stage "$scratch/ws"
cd "$scratch/ws"
"${BLOOD:-blood}" check
for p in catalog progress startup compact native-acquire native-node;do "${BLOOD:-blood}" lint "$p";done
python3 "$here/privacy.py" "$scratch/ws"
case "${1:-check}" in
check) ;;
native)
 if [[ $# != 4 ]];then echo 'Usage: test.sh native PRIVATE_PRIOR_MAX32_PREFIX PRIVATE_VERIFIED_CAPACITY_PREFIX PRIVATE_EXACT_ROSTER' >&2;exit 2;fi
 "${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$scratch/blood-tn10-unified-compact"
 python3 "$here/verify_cli.py" "$scratch/blood-tn10-unified-compact" "$2" "$3" "$4" "$scratch/runtime"
 ;;
*) exit 2;;
esac

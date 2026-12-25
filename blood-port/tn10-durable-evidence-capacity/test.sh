#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-capacity.XXXXXX")"
echo "Capacity overlay workspace: $scratch"
if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then trap 'rm -rf -- "$scratch"' EXIT;fi
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$scratch/tmp";export TMPDIR="$scratch/tmp" BLOOD_PKG_CACHE="$scratch/pkg-cache"
base=unified
if [[ "${1:-check}" == readiness ]];then base=readiness;fi
python3 "$here/stage.py" --stage "$scratch/ws" --base "$base"
cd "$scratch/ws"
"${BLOOD:-blood}" check
for p in catalog progress startup native-acquire;do "${BLOOD:-blood}" lint "$p";done
# Test-only additions after exact production stage verification; never
# included in the release executable. Same-package private parser tests.
for p in catalog progress startup;do cp "$here/$p-capacity-tests.blood.fixture" "$p/capacity_tests.blood";done
for p in catalog progress startup;do "${BLOOD:-blood}" test "$p" --engine vm -k 'vm capacity' --timeout 180;rm "$p/capacity_tests.blood";done
python3 "$here/../tn10-unified-native-node/privacy.py" "$scratch/ws"
case "${1:-check}" in
check) ;;
native)
 if [[ $# != 3 ]];then echo 'Usage: test.sh native PRIVATE_MAX32_SOURCE_PREFIX PRIVATE_EXACT_ROSTER' >&2;exit 2;fi
 "${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$scratch/blood-tn10-capacity"
 python3 "$here/smoke.py" "$scratch/blood-tn10-capacity" "$2" "$3" "$scratch/runtime"
 ;;
readiness)
 if [[ $# != 2 ]];then echo 'Usage: test.sh readiness PRIVATE_VERIFIED_CAPACITY_RUNTIME' >&2;exit 2;fi
 "${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$scratch/blood-tn10-capacity-readiness"
 python3 "$here/verify_readiness.py" "$scratch/blood-tn10-capacity-readiness" "$2" "$scratch/readiness"
 ;;
*) exit 2;;
esac

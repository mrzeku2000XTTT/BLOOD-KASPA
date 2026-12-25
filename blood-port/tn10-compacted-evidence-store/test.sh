#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-compact-evidence.XXXXXX")"
echo "Compact source-bound evidence workspace: $scratch"
if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then trap 'rm -rf -- "$scratch"' EXIT;fi
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$scratch/tmp";export TMPDIR="$scratch/tmp" BLOOD_PKG_CACHE="$scratch/pkg-cache"
python3 "$here/stage.py" "$scratch/ws"
cd "$scratch/ws"
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint compact
cp "$here/capacity-tests.blood.fixture" compact/capacity_tests.blood
"${BLOOD:-blood}" test compact --engine vm -k 'vm compact' --timeout 180
rm compact/capacity_tests.blood
python3 "$here/privacy.py" "$scratch/ws"
case "${1:-check}" in
check) ;;
native)
 if [[ $# != 4 ]];then echo 'Usage: test.sh native PRIVATE_PRIOR_MAX32_PREFIX PRIVATE_VERIFIED_CAPACITY_PREFIX PRIVATE_EXACT_ROSTER' >&2;exit 2;fi
 # These helpers are test-only. No production package exposes the stage
 # pause or original-fixture CLI. Genuine previous runtime root/reference
 # construction re-used without making any fake proof or source objects.
 cp "$here/fixture-driver.blood.entry" compact/main.blood
 cp "$here/native-context-fixture.blood.entry" native-acquire/compact_fixture.blood
 sed -i 's/src:".",caps:\[.Fs\]/entry:"kaspa.compact_evidence.main",src:".",caps:[.Fs,.Env,.Stdio]/; s/deps:\[/deps:[Dep{name:"kaspa_tn10_native_acquisition_node",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_tn10_node_startup",caps:[.Fs]},Dep{name:"kaspa_tn10_node_evidence_coordinator",caps:[.Fs]},/' compact/package.blood
 "${BLOOD:-blood}" check
 "${BLOOD:-blood}" lint compact
 "${BLOOD:-blood}" lint native-acquire
 "${BLOOD:-blood}" build kaspa.compact_evidence.main --release -o "$scratch/compact-fixture"
 python3 "$here/smoke.py" "$scratch/compact-fixture" "$2" "$3" "$4" "$scratch/runtime"
 ;;
*) exit 2;;
esac

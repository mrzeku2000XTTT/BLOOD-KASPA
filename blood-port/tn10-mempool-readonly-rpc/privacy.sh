#!/usr/bin/env bash
# Compiler-only external fixture evidence constructor/read negatives in
# disposable staged archive test workspace. Never execute the attempts.
set -euo pipefail
cd "$1";test -d mempool -a -d rpc;test ! -e probe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood; rm -rf probe probe.log' EXIT
mkdir probe
printf 'Package{name:"external_mempool_fixture_probe",src:".",caps:[],deps:[Dep{name:"kaspa_mempool_validation"}]}\n' > probe/package.blood
sed -i 's/members:\[/members:["probe",/' workspace.blood
probe_one(){
 local name="$1" code="$2"
 printf 'namespace external_mempool_fixture_probe\n%s\n' "$code" > probe/attempt.blood
 if "${BLOOD:-blood}" check probe > probe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' probe.log >/dev/null || ! grep -F 'probe/attempt.blood' probe.log >/dev/null;then cat probe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one fixture_entry_constructor 'pub fn attempt()->kaspa.mempool_validation.FixtureReviewEntry{kaspa.mempool_validation.FixtureReviewEntry{transaction_id:[0u8;32],full_hash:[0u8;32],canonical:[],fee:.Some(1),orphan:false,missing:[]}}'
probe_one fixture_entry_fee_field 'pub fn attempt(e:kaspa.mempool_validation.FixtureReviewEntry)->Option<u64>{e.fee}'
echo "2/2 new external fixture evidence probes refused compilation."

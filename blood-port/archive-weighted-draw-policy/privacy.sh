#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d mempool -a ! -e weightedprobe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood; rm -rf weightedprobe weightedprobe.log' EXIT
mkdir weightedprobe
cat > weightedprobe/package.blood <<'PKG'
Package{name:"external_archive_weighted_probe",src:".",caps:[],deps:[Dep{name:"kaspa_mempool_validation"}]}
PKG
sed -i 's/members:\[/members:["weightedprobe",/' workspace.blood
probe_one(){
 local name="$1" code="$2"
 printf 'namespace external_archive_weighted_probe\n%s\n' "$code" > weightedprobe/attempt.blood
 if "${BLOOD:-blood}" check weightedprobe > weightedprobe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' weightedprobe.log >/dev/null || ! grep -F 'weightedprobe/attempt.blood' weightedprobe.log >/dev/null;then cat weightedprobe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one sealed_weighted_items 'pub fn attempt(p:kaspa.mempool_validation.WeightedFrontier)->Vec<kaspa.mempool_validation.WeightedEntry>{p.entries.clone()}'
probe_one sealed_mutating_scope 'pub fn attempt(p:kaspa.mempool_validation.MutatingWeightState)->kaspa.mempool_validation.PriorityScope{p.scope}'
probe_one private_archive_issuer 'pub fn attempt(){let _=kaspa.mempool_validation.make_weighted([],.Archived,.Some(688),[0u8;32])}'
echo "3/3 external weighted scope/private issuer probes refused compilation"

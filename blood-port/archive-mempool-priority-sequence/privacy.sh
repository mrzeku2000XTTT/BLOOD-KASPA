#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d mempool -a ! -e priorityprobe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood; rm -rf priorityprobe priorityprobe.log' EXIT
mkdir priorityprobe
cat > priorityprobe/package.blood <<'PKG'
Package{name:"external_archive_priority_probe",src:".",caps:[],deps:[Dep{name:"kaspa_mempool_validation"}]}
PKG
sed -i 's/members:\[/members:["priorityprobe",/' workspace.blood
probe_one(){
 local name="$1" code="$2"
 printf 'namespace external_archive_priority_probe\n%s\n' "$code" > priorityprobe/attempt.blood
 if "${BLOOD:-blood}" check priorityprobe > priorityprobe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' priorityprobe.log >/dev/null || ! grep -F 'priorityprobe/attempt.blood' priorityprobe.log >/dev/null;then cat priorityprobe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one sealed_frontier 'pub fn attempt(p:kaspa.mempool_validation.ArchivePriority)->Vec<kaspa.mempool_validation.PriorityItem>{p.items.clone()}'
probe_one sealed_scope 'pub fn attempt(p:kaspa.mempool_validation.SequenceReview)->kaspa.mempool_validation.PriorityScope{p.scope}'
probe_one private_issuer 'pub fn attempt(){let _=kaspa.mempool_validation.sequence_start([],kaspa.mempool_validation.SequencePolicy{mass:10,lanes:1,gas:0},.Archived,.Some(688),[0u8;32])}'
echo "3/3 external priority/sequence scope issuer probes refused compilation"

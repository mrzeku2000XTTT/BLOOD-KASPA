#!/usr/bin/env bash
# New sealed archival selection report is not a caller-issued plan.
set -euo pipefail
cd "$1"; test -d mempool -a ! -e probe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood; rm -rf probe probe.log' EXIT
mkdir probe
cat > probe/package.blood <<'PKG'
Package{name:"external_archive_template_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_mempool_validation",caps:[.Fs]}]}
PKG
sed -i 's/members:\[/members:["probe",/' workspace.blood
probe_one(){
 local name="$1" code="$2"
 printf 'namespace external_archive_template_probe\n%s\n' "$code" > probe/attempt.blood
 if "${BLOOD:-blood}" check probe > probe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' probe.log >/dev/null || ! grep -F 'probe/attempt.blood' probe.log >/dev/null;then cat probe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one private_selection_read 'pub fn attempt(s:kaspa.mempool_validation.ArchiveSelection)->u64{s.items.len()}'
probe_one private_plan_generation 'pub fn attempt(s:kaspa.mempool_validation.ArchiveSelection)->Vec<u8>{s.generation}'
probe_one plan_constructor 'pub fn attempt()->kaspa.mempool_validation.ArchiveSelection{kaspa.mempool_validation.ArchiveSelection{generation:[],root:[],row:5000,budget:500000,items:[],ready:0,orphan:0,accepted_tracked:0,fee:0,normalized:0,compute:0,transient:0,storage:0}}'
echo "3/3 external selection plan field/constructor probes refused compilation."

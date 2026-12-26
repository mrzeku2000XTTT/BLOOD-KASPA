#!/usr/bin/env bash
# New private helpers remain inaccessible to other packages.
set -euo pipefail
cd "$1"; test -d mempool -a ! -e probe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood; rm -rf probe probe.log' EXIT
mkdir probe
cat > probe/package.blood <<'PKG'
Package{name:"external_archive_checkpoint_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_mempool_validation",caps:[.Fs]},Dep{name:"kaspa_historical_indexed_state_replay"}]}
PKG
sed -i 's/members:\[/members:["probe",/' workspace.blood
probe_one(){
 local name="$1" code="$2"
 printf 'namespace external_archive_checkpoint_probe\n%s\n' "$code" > probe/attempt.blood
 if "${BLOOD:-blood}" check probe > probe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' probe.log >/dev/null || ! grep -F 'probe/attempt.blood' probe.log >/dev/null;then cat probe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one private_checkpoint_wire 'pub fn attempt(s:kaspa.mempool_validation.ArchiveMemSession){let _=kaspa.mempool_validation.checkpoint_wire(s)}'
probe_one private_observed_path_pin 'pub fn attempt(p:Vec<kaspa.historical_indexed.ChildProof>){let _=kaspa.mempool_validation.observed_path_pin(p)}'
probe_one private_checkpoint_name 'pub fn attempt(p:str){let _=kaspa.mempool_validation.checkpoint_name(p,[0u8;32])}'
echo "3/3 new external checkpoint private helper probes refused compilation."

#!/usr/bin/env bash
# Separate compile-only boundary attacks, never executed.
set -euo pipefail
cd "$1";test -d mempool -a -d disk;test ! -e probe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood; rm -rf probe probe.log' EXIT
mkdir probe
cat > probe/package.blood <<'PKG'
Package{name:"external_archive_mem_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_mempool_validation",caps:[.Fs]},Dep{name:"kaspa_archive_indexed_persistent_state",caps:[.Fs]},Dep{name:"kaspa_historical_indexed_state_replay"},Dep{name:"kaspa_utxo_availability_evidence"}]}
PKG
sed -i 's/members:\[/members:["probe",/' workspace.blood
probe_one(){
 local name="$1" code="$2"
 printf 'namespace external_archive_mem_probe\n%s\n' "$code" > probe/attempt.blood
 if "${BLOOD:-blood}" check probe > probe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' probe.log >/dev/null || ! grep -F 'probe/attempt.blood' probe.log >/dev/null;then cat probe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one session_pool_read 'pub fn attempt(s:kaspa.mempool_validation.ArchiveMemSession)->kaspa.mempool_validation.Pool{s.pool}'
probe_one session_generation_read 'pub fn attempt(s:kaspa.mempool_validation.ArchiveMemSession)->Vec<u8>{s.generation}'
probe_one private_accepted_full 'pub fn attempt(p:Vec<kaspa.historical_indexed.ChildProof>){let _=kaspa.mempool_validation.accepted_full(p,[0u8;32])}'
probe_one private_new_pool 'pub fn attempt(b:kaspa.historical_indexed.Bound,f:kaspa.utxo_availability.FullState,p:kaspa.mempool_validation.Policy,q:Vec<kaspa.historical_indexed.ChildProof>){let _=kaspa.mempool_validation.fresh_pool(b,f,p,q)}'
probe_one session_constructor 'pub fn attempt(w:kaspa.archive_indexed_disk.Witness,b:kaspa.historical_indexed.Bound,f:kaspa.utxo_availability.FullState,p:kaspa.mempool_validation.Pool)->kaspa.mempool_validation.ArchiveMemSession{kaspa.mempool_validation.ArchiveMemSession{path:"x",witness:w.clone(),bound:b.clone(),full:f.clone(),pool:p.clone(),proof_path:[],generation:[],revision:0,tracked:[]}}'
echo "5/5 new external archive session/authority probes refused compilation."

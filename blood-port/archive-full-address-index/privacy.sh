#!/usr/bin/env bash
set -euo pipefail
root="$1";cd "$root"
[[ ! -e probe ]]
mkdir probe;cp workspace.blood workspace.before-privacy
trap 'mv workspace.before-privacy workspace.blood;rm -rf probe probe-result.log' EXIT
sed -Ei 's/\], *toolchain:/,"probe"],toolchain:/' workspace.blood
grep -F '"probe"]' workspace.blood >/dev/null
cat > probe/package.blood <<'BLOOD'
Package{name:"full_archive_address_external_probe",src:".",caps:[.Fs],
 deps:[Dep{name:"kaspa_full_archive_address_index",caps:[.Fs]},Dep{name:"kaspa_archive_continuous_pruning_full"},Dep{name:"kaspa_archive_indexed_persistent_state",caps:[.Fs]}]}
BLOOD
printf 'namespace full_archive_address_external\npub fn attempt(i:kaspa.archive_address_index.FullIndex)->u64{kaspa.archive_address_index.full_summary(i).revision}\n' >probe/probe.blood
"${BLOOD:-blood}" check probe
echo "Public dependency control compiled."
probe_one(){
 local name="$1" code="$2"
 printf 'namespace full_archive_address_external\n%s\n' "$code" >probe/probe.blood
 if "${BLOOD:-blood}" check probe >probe-result.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' probe-result.log >/dev/null || ! grep -F 'probe/probe.blood' probe-result.log >/dev/null;then cat probe-result.log;exit 1;fi
 echo "$name: refused";cat probe-result.log
}
probe_one index_forge 'pub fn attempt(i:kaspa.archive_address_index.Index)->kaspa.archive_address_index.FullIndex{kaspa.archive_address_index.FullIndex{index:i,source:[],sequence:[],state_digest:[],generation:[],revision:0,active_pointer_checked:true}}'
probe_one index_read 'pub fn attempt(i:kaspa.archive_address_index.FullIndex)->u64{i.revision}'
probe_one private_row_issuer 'pub fn attempt(){let _=kaspa.archive_address_index.assemble(5000,[0u8;32],[0u8;32],0,0,[])}'
probe_one private_status_issuer 'pub fn attempt(p:kaspa.archive_full.Proof,a:kaspa.archive_indexed_disk.FullActive){let _=kaspa.archive_address_index.bind_full(p,a,true)}'
probe_one full_active_forge 'pub fn attempt(r:kaspa.archive_full.StateReceipt,a:kaspa.archive_indexed_disk.Active)->kaspa.archive_indexed_disk.FullActive{kaspa.archive_indexed_disk.FullActive{source:[],receipt:r,storage:a}}'
echo "All 5 external negative probes refused compilation."

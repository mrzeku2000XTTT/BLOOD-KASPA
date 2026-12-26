#!/usr/bin/env bash
set -euo pipefail
cd "$1";[[ ! -e probe ]];mkdir probe;cp workspace.blood workspace.before-privacy
trap 'mv workspace.before-privacy workspace.blood;rm -rf probe probe-result.log' EXIT
sed -Ei 's/\], *toolchain:/,"probe"], toolchain:/' workspace.blood
grep -F '"probe"]' workspace.blood >/dev/null
cat >probe/package.blood <<'BLOOD'
Package{name:"archive_hd_rpc_external_probe",src:".",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Env,.Stdio],deps:[Dep{name:"kaspa_archived_address_index",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Env,.Stdio]},Dep{name:"kaspa_wallet_hd_public",caps:[.Env,.Stdio]}]}
BLOOD
printf 'namespace archive_hd_rpc_external\npub fn attempt(i:kaspa.archive_address_index.Index,k:kaspa.wallet_hd_public.ExtendedPub)->u64{kaspa.archive_address_index.summary(i).row+kaspa.wallet_hd_public.inspect(k).child_number.to_u64()}\n' >probe/probe.blood
"${BLOOD:-blood}" check probe;echo "Public dependency control compiled."
probe_one(){
 local name="$1" code="$2"
 printf 'namespace archive_hd_rpc_external\n%s\n' "$code" >probe/probe.blood
 if "${BLOOD:-blood}" check probe >probe-result.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' probe-result.log >/dev/null || ! grep -F 'probe/probe.blood' probe-result.log >/dev/null;then cat probe-result.log;exit 1;fi
 echo "$name: refused";cat probe-result.log
}
probe_one index_forge 'pub fn attempt()->kaspa.archive_address_index.Index{kaspa.archive_address_index.Index{row:5000,root:[],block:[0u8;32],daa:0,rows:[],buckets:std.BTreeMap.new(),total:0}}'
probe_one hd_root_forge 'pub fn attempt()->kaspa.wallet_hd_public.ExtendedPub{kaspa.wallet_hd_public.ExtendedPub{version:.Kpub,depth:0,parent:[0u8;4],child:0,chain:[0u8;32],key:[0u8;33]}}'
probe_one private_root_bypass 'pub fn attempt(i:kaspa.archive_address_index.Index,q:kaspa.archive_address_index.HdWire){let _=kaspa.archive_address_index.hd_result(i,q)}'
probe_one private_query 'pub fn attempt(){let _=kaspa.archive_address_index.read_hd([])}'
echo "All 4 external privacy probes refused compilation."

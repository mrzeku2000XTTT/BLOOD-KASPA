#!/usr/bin/env bash
set -euo pipefail
cd "$1";[[ ! -e probe ]];mkdir probe;cp workspace.blood workspace.before-privacy
trap 'mv workspace.before-privacy workspace.blood;rm -rf probe probe-result.log' EXIT
sed -Ei 's/\], *toolchain:/,"probe"], toolchain:/' workspace.blood
grep -F '"probe"]' workspace.blood >/dev/null
cat >probe/package.blood <<'BLOOD'
Package{name:"archive_wallet_rpc_external_probe",src:".",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Env,.Stdio],deps:[Dep{name:"kaspa_archived_address_index",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Env,.Stdio]}]}
BLOOD
printf 'namespace archive_wallet_rpc_external\npub fn attempt(i:kaspa.archive_address_index.Index)->u64{kaspa.archive_address_index.summary(i).row}\n' >probe/probe.blood
"${BLOOD:-blood}" check probe;echo "Public dependency control compiled."
probe_one(){
 local name="$1" code="$2"
 printf 'namespace archive_wallet_rpc_external\n%s\n' "$code" >probe/probe.blood
 if "${BLOOD:-blood}" check probe >probe-result.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' probe-result.log >/dev/null || ! grep -F 'probe/probe.blood' probe-result.log >/dev/null;then cat probe-result.log;exit 1;fi
 echo "$name: refused";cat probe-result.log
}
probe_one index_forge 'pub fn attempt()->kaspa.archive_address_index.Index{kaspa.archive_address_index.Index{row:5000,root:[],block:[0u8;32],daa:0,rows:[],buckets:std.BTreeMap.new(),total:0}}'
probe_one forged_root_issuer 'pub fn attempt() needs {std.sys.Fs}{let _=kaspa.archive_address_index.pinned_index("none",5000,[0u8;32])}'
probe_one wire_response_bypass 'pub fn attempt(i:kaspa.archive_address_index.Index)->Vec<u8>{kaspa.archive_address_index.reply_head(i,1)}'
probe_one private_dispatch 'pub fn attempt(i:kaspa.archive_address_index.Index){let _=kaspa.archive_address_index.dispatch(i,[])}'
echo "All 4 external privacy probes refused compilation."

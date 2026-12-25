#!/usr/bin/env bash
set -euo pipefail
mode="$1";root="$2"
cd "$root"
[[ ! -e probe ]]
mkdir probe
cp workspace.blood workspace.before-privacy
trap 'mv workspace.before-privacy workspace.blood; rm -rf probe probe-result.log' EXIT
sed -Ei 's/\], *toolchain:/,"probe"], toolchain:/' workspace.blood
grep -F '"probe"]' workspace.blood >/dev/null
positive(){
 printf 'namespace index_external\n%s\n' "$1" >probe/probe.blood
 "${BLOOD:-blood}" check probe
 echo "$mode public dependency control: compiled"
}
probe_one(){
 local name="$1" code="$2"
 printf 'namespace index_external\n%s\n' "$code" >probe/probe.blood
 if "${BLOOD:-blood}" check probe >probe-result.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' probe-result.log >/dev/null || ! grep -F 'probe/probe.blood' probe-result.log >/dev/null;then cat probe-result.log;exit 1;fi
 echo "$name: refused";cat probe-result.log
}
if [[ "$mode" == current ]];then
 cat >probe/package.blood <<'EOF'
Package{name:"wallet_index_external_probe",src:".",caps:[.Fs], deps:[Dep{name:"kaspa_wallet_index_rpc",caps:[.Fs]},Dep{name:"kaspa_mining_rpc_refusal",caps:[.Fs]}]}
EOF
 positive 'pub fn attempt()->bool{kaspa.wallet_index_rpc.method(1052).is_some()}'
 probe_one gate_forgery 'pub fn attempt()->kaspa.mining_rpc.Gate{kaspa.mining_rpc.Gate{phase:.GenesisOnly,epoch:1,marker:[],generation:.None}}'
 probe_one private_wire 'pub fn attempt()->Vec<u8>{kaspa.wallet_index_rpc.error_wire(1,.Balance,"false balance")}'
 probe_one private_parser 'pub fn attempt(){let _=kaspa.wallet_index_rpc.fields([])}'
elif [[ "$mode" == archive ]];then
 cat >probe/package.blood <<'EOF'
Package{name:"wallet_index_external_probe",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_archived_address_index",caps:[.Fs,.Env,.Stdio]}]}
EOF
 positive 'pub fn attempt(i:kaspa.archive_address_index.Index)->u64{kaspa.archive_address_index.summary(i).row}'
 probe_one index_forgery 'pub fn attempt()->kaspa.archive_address_index.Index{kaspa.archive_address_index.Index{row:5000,root:[],block:[0u8;32],daa:0,rows:[],buckets:std.BTreeMap.new(),total:0}}'
 probe_one index_read 'pub fn attempt(v:kaspa.archive_address_index.Index)->u64{v.row}'
 probe_one private_fixture 'pub fn attempt(){let _=kaspa.archive_address_index.archive_fixture(5000)}'
else
 exit 2
fi
echo "All 3 $mode external privacy probes refused compilation."

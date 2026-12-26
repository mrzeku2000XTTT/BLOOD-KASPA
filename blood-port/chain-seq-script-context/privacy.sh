#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d exec -a ! -e probe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood; rm -rf probe probe.log' EXIT
mkdir probe
cat > probe/package.blood <<'PKG'
Package{name:"external_chain_seq_probe",src:".",caps:[],deps:[Dep{name:"kaspa_archive_chain_seq_script"},Dep{name:"kaspa_transaction_validation"},Dep{name:"kaspa_transaction_context_validation"},Dep{name:"kaspa_script_v1_context"},Dep{name:"kaspa_covenant_context"}]}
PKG
sed -i 's/members:\[/members:["probe",/' workspace.blood
printf 'namespace external_chain_seq_probe\npub fn positive(s:kaspa.archive_seq_accessor.Accessor){let _=kaspa.archive_seq_accessor.review(s)}\n' > probe/attempt.blood
"${BLOOD:-blood}" check probe
probe_one(){
 local name="$1" expected="$2" code="$3" ns="${4:-external_chain_seq_probe}"
 printf 'namespace %s\n%s\n' "$ns" "$code" > probe/attempt.blood
 if "${BLOOD:-blood}" check probe > probe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei "$expected" probe.log >/dev/null || ! grep -F 'probe/attempt.blood' probe.log >/dev/null;then cat probe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one accessor_opaque 'sealed_field_read' 'pub fn attempt(s:kaspa.archive_seq_accessor.Accessor){let _=s.entries.clone()}'
probe_one archive_opaque 'sealed_field_read' 'pub fn attempt(s:kaspa.archive_seq_accessor.Archive){let _=s.authority}'
probe_one accessor_forgery 'sealed_field_(construct|write)|private_field|sealed_struct|privacy_violation: priv struct literal' 'pub fn attempt()->kaspa.archive_seq_accessor.Accessor{kaspa.archive_seq_accessor.Accessor{pin:[],child:1,parent:0,parent_score:0,header_daa:0,parent_daa:0,entries:[]}}'
probe_one interpreter_bypass 'unbound_name.*run_checked|privacy_violation.*run_checked' 'pub fn attempt(t:kaspa.validation.Tx,v:[kaspa.context_validation.UtxoEntry],c:kaspa.v1_context.V1Context,x:kaspa.covenant.Context){let _=kaspa.chain_seq_script.run_checked(t,v,c,x,0,.None)}'
probe_one namespace_spoof 'sealed_field_read' 'pub fn attempt(s:kaspa.archive_seq_accessor.Accessor){let _=s.entries.clone()}' kaspa.archive_seq_accessor
echo "5/5 external authority and private VM bypass probes refused compilation"

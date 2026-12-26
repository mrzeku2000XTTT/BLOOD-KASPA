#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d runtime -a ! -e probe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood;rm -rf probe probe.log' EXIT
mkdir probe
cat > probe/package.blood <<'PKG'
Package{name:"external_runtime_count_probe",src:".",caps:[],deps:[Dep{name:"kaspa_runtime_sigop_count"},Dep{name:"kaspa_transaction_validation"},Dep{name:"kaspa_transaction_context_validation"},Dep{name:"kaspa_script_v1_context"},Dep{name:"kaspa_covenant_context"}]}
PKG
sed -i 's/members:\[/members:["probe",/' workspace.blood
printf 'namespace external_runtime_count_probe\npub fn positive(t:kaspa.validation.Tx,v:[kaspa.context_validation.UtxoEntry],c:kaspa.v1_context.V1Context){let _=kaspa.runtime_sigop.count_input(t,v,c,0,.None)}\n' > probe/attempt.blood
"${BLOOD:-blood}" check probe
probe_one(){
 local name="$1" expected="$2" code="$3" ns="${4:-external_runtime_count_probe}"
 printf 'namespace %s\n%s\n' "$ns" "$code" > probe/attempt.blood
 if "${BLOOD:-blood}" check probe > probe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei "$expected" probe.log >/dev/null || ! grep -F 'probe/attempt.blood' probe.log >/dev/null;then cat probe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one private_unlimited_runner 'unbound_name.*run_count_mode|privacy_violation.*run_count_mode' 'pub fn attempt(t:kaspa.validation.Tx,v:[kaspa.context_validation.UtxoEntry],c:kaspa.v1_context.V1Context,x:kaspa.covenant.Context){let _=kaspa.runtime_sigop.run_count_mode(t,v,c,x,0,.None,true)}'
probe_one same_namespace_spoof 'unbound_name.*run_count_mode|privacy_violation.*run_count_mode' 'pub fn attempt(t:kaspa.validation.Tx,v:[kaspa.context_validation.UtxoEntry],c:kaspa.v1_context.V1Context,x:kaspa.covenant.Context){let _=run_count_mode(t,v,c,x,0,.None,true)}' kaspa.runtime_sigop
probe_one private_checked_runner 'unbound_name.*run_checked|privacy_violation.*run_checked' 'pub fn attempt(t:kaspa.validation.Tx,v:[kaspa.context_validation.UtxoEntry],c:kaspa.v1_context.V1Context,x:kaspa.covenant.Context){let _=kaspa.runtime_sigop.run_checked(t,v,c,x,0,.None)}'
echo '3/3 external private runner and namespace-spoof probes refused'

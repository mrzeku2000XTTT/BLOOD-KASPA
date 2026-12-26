#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d lane -a ! -e probe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood;rm -rf probe probe.log' EXIT
mkdir probe
cat > probe/package.blood <<'PKG'
Package{name:"external_lane_probe",src:".",caps:[],deps:[Dep{name:"kaspa_user_lane_script_context"},Dep{name:"kaspa_covenant_context"},Dep{name:"kaspa_transaction_validation"},Dep{name:"kaspa_transaction_context_validation"},Dep{name:"kaspa_script_v1_context"}]}
PKG
sed -i 's/members:\[/members:["probe",/' workspace.blood
printf 'namespace external_lane_probe\npub fn positive(t:kaspa.validation.Tx,v:[kaspa.context_validation.UtxoEntry],c:kaspa.v1_context.V1Context){let _=kaspa.user_lane_script.review_lane(t,v,c,.None);let _=kaspa.covenant.check_lane_context(t,v,c)}\n' > probe/attempt.blood
"${BLOOD:-blood}" check probe
probe_one(){
 local name="$1" expected="$2" code="$3" ns="${4:-external_lane_probe}"
 printf 'namespace %s\n%s\n' "$ns" "$code" > probe/attempt.blood
 if "${BLOOD:-blood}" check probe > probe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei "$expected" probe.log >/dev/null || ! grep -F 'probe/attempt.blood' probe.log >/dev/null;then cat probe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one private_scope 'unbound_name.*check_context_scope|privacy_violation.*check_context_scope|unbound_name: kaspa.covenant' 'pub fn attempt(t:kaspa.validation.Tx,v:[kaspa.context_validation.UtxoEntry],c:kaspa.v1_context.V1Context){let _=kaspa.covenant.check_context_scope(t,v,c,true)}'
probe_one private_step 'unbound_name.*covenant_step_scope|privacy_violation.*covenant_step_scope|unbound_name: kaspa.covenant' 'pub fn attempt(t:kaspa.validation.Tx,v:[kaspa.context_validation.UtxoEntry],c:kaspa.v1_context.V1Context){let _=kaspa.covenant.covenant_step_scope(t,v,c,.Some(0),0xcb,[],1000,true)}'
probe_one private_vm 'unbound_name.*run_checked|privacy_violation.*run_checked|unbound_name: kaspa.user_lane_script' 'pub fn attempt(t:kaspa.validation.Tx,v:[kaspa.context_validation.UtxoEntry],c:kaspa.v1_context.V1Context,x:kaspa.covenant.Context){let _=kaspa.user_lane_script.run_checked(t,v,c,x,0,.None)}'
probe_one same_namespace_spoof 'unbound_name.*check_context_scope|privacy_violation.*check_context_scope|unbound_name: kaspa.covenant' 'pub fn attempt(t:kaspa.validation.Tx,v:[kaspa.context_validation.UtxoEntry],c:kaspa.v1_context.V1Context){let _=check_context_scope(t,v,c,true)}' kaspa.covenant
echo '4/4 private lane scope and VM bypass probes refused compilation'

#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d budget -a ! -e probe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood;rm -rf probe probe.log' EXIT
mkdir probe
cat > probe/package.blood <<'PKG'
Package{name:"external_budget_probe",src:".",caps:[],deps:[Dep{name:"kaspa_script_budget_policy"},Dep{name:"kaspa_transaction_validation"},Dep{name:"kaspa_transaction_context_validation"},Dep{name:"kaspa_script_v1_context"},Dep{name:"kaspa_covenant_context"}]}
PKG
sed -i 's/members:\[/members:["probe",/' workspace.blood
printf 'namespace external_budget_probe\npub fn positive(){let _=kaspa.script_budget.estimate([],[],100000)}\n' > probe/attempt.blood
"${BLOOD:-blood}" check probe
probe_one(){
 local name="$1" expected="$2" code="$3" ns="${4:-external_budget_probe}"
 printf 'namespace %s\n%s\n' "$ns" "$code" > probe/attempt.blood
 if "${BLOOD:-blood}" check probe > probe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei "$expected" probe.log >/dev/null || ! grep -F 'probe/attempt.blood' probe.log >/dev/null;then cat probe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one internal_script_runner 'unbound_name.*run_checked|privacy_violation.*run_checked' 'pub fn attempt(t:kaspa.validation.Tx,v:[kaspa.context_validation.UtxoEntry],c:kaspa.v1_context.V1Context,x:kaspa.covenant.Context){let _=kaspa.script_budget_vm.run_checked(t,v,c,x,0,.None)}'
probe_one same_namespace_spoof 'unbound_name.*run_checked|privacy_violation.*run_checked' 'pub fn attempt(t:kaspa.validation.Tx,v:[kaspa.context_validation.UtxoEntry],c:kaspa.v1_context.V1Context,x:kaspa.covenant.Context){let _=run_checked(t,v,c,x,0,.None)}' kaspa.script_budget_vm
probe_one private_static_parser 'unbound_name: kaspa.script_budget|unbound_name.*scan|privacy_violation.*scan' 'pub fn attempt(){let _=kaspa.script_budget.scan([])}'
echo '3/3 external private runner/scanner bypass probes refused compilation'

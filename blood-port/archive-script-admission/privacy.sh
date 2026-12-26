#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d admission -a ! -e probe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood;rm -rf probe probe.log' EXIT
mkdir probe
cat > probe/package.blood <<'PKG'
Package{name:"external_admission_probe",src:".",caps:[],deps:[Dep{name:"kaspa_archive_script_admission"},Dep{name:"kaspa_historical_transaction_acceptance"},Dep{name:"kaspa_transaction_validation"},Dep{name:"kaspa_transaction_context_validation"},Dep{name:"kaspa_script_v1_context"},Dep{name:"kaspa_covenant_context"}]}
PKG
sed -i 's/members:\[/members:["probe",/' workspace.blood
printf 'namespace external_admission_probe\npub fn positive(b:kaspa.historical_tx.Bound){let _=kaspa.archive_script_admission.review_own(b,1)}\n' > probe/attempt.blood
"${BLOOD:-blood}" check probe
probe_one(){
 local name="$1" expected="$2" code="$3" ns="${4:-external_admission_probe}"
 printf 'namespace %s\n%s\n' "$ns" "$code" > probe/attempt.blood
 if "${BLOOD:-blood}" check probe > probe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei "$expected" probe.log >/dev/null || ! grep -F 'probe/attempt.blood' probe.log >/dev/null;then cat probe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one sealed_review 'sealed_field_read' 'pub fn attempt(r:kaspa.archive_script_admission.Review){let _=r.report.clone()}'
probe_one forged_review 'priv struct literal|sealed_field_(construct|write)' 'pub fn attempt(r:kaspa.archive_script_admission.Report)->kaspa.archive_script_admission.Review{kaspa.archive_script_admission.Review{report:r.clone()}}'
probe_one raw_receipt_runner 'unbound_name.*exact_runtime|privacy_violation.*exact_runtime|unbound_name: kaspa.archive_script_admission' 'pub fn attempt(o:kaspa.historical_tx.OriginalBody,s:kaspa.historical_tx.Spend){let _=kaspa.archive_script_admission.exact_runtime(o,s,0)}'
probe_one same_namespace_spoof 'unbound_name.*exact_runtime|privacy_violation.*exact_runtime|unbound_name: kaspa.archive_script_admission' 'pub fn attempt(o:kaspa.historical_tx.OriginalBody,s:kaspa.historical_tx.Spend){let _=exact_runtime(o,s,0)}' kaspa.archive_script_admission
probe_one original_body_authority 'sealed_field_read' 'pub fn attempt(b:kaspa.historical_tx.Bound){let _=b.block}'
echo '5/5 external private review, raw receipt runner and original authority probes refused compilation'

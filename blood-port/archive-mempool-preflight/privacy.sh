#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d mempool -a ! -e preflightprobe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood;rm -rf preflightprobe preflightprobe.log' EXIT
mkdir preflightprobe
cat > preflightprobe/package.blood <<'PKG'
Package{name:"external_archive_preflight_probe",src:".",caps:[],deps:[Dep{name:"kaspa_mempool_validation"}]}
PKG
sed -i 's/members:\[/members:["preflightprobe",/' workspace.blood
printf 'namespace external_archive_preflight_probe\npub fn positive(s:kaspa.mempool_validation.PromotionSession,raw:[u8]){let _=kaspa.mempool_validation.review_archive_preflight(s,raw,.Allowed)}\n' > preflightprobe/attempt.blood
"${BLOOD:-blood}" check preflightprobe
probe_one(){
 local name="$1" expected="$2" code="$3"
 printf 'namespace external_archive_preflight_probe\n%s\n' "$code" > preflightprobe/attempt.blood
 if "${BLOOD:-blood}" check preflightprobe > preflightprobe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei "$expected" preflightprobe.log >/dev/null || ! grep -F 'preflightprobe/attempt.blood' preflightprobe.log >/dev/null;then cat preflightprobe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one private_archive_scope 'unbound_name: kaspa.mempool_validation|unbound_name.*pf_run|privacy_violation.*pf_run' 'pub fn attempt(t:kaspa.mempool_validation.PreflightTx,l:kaspa.mempool_validation.PreflightLimits){let _=kaspa.mempool_validation.pf_run(t,[],[],[],l,.Allowed,.Archive)}'
probe_one sealed_root 'sealed_field_read' 'pub fn attempt(s:kaspa.mempool_validation.PromotionSession){let _=s.full.clone()}'
probe_one private_scope_constructor 'unbound_name: kaspa.mempool_validation|unbound_name.*pf_make_review|privacy_violation.*pf_make_review' 'pub fn attempt(t:kaspa.mempool_validation.PreflightTx){let _=kaspa.mempool_validation.pf_make_review(t,.Archive)}'
echo "3/3 external private archive scope and rooted validation probes refused compilation"

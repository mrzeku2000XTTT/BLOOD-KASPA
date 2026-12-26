#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d mempool -a ! -e revalidationprobe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood;rm -rf revalidationprobe revalidationprobe.log' EXIT
mkdir revalidationprobe
cat > revalidationprobe/package.blood <<'PKG'
Package{name:"external_archive_revalidation_probe",src:".",caps:[],deps:[Dep{name:"kaspa_mempool_validation"}]}
PKG
sed -i 's/members:\[/members:["revalidationprobe",/' workspace.blood
printf 'namespace external_archive_revalidation_probe\npub fn positive(s:kaspa.mempool_validation.PromotionSession,t:kaspa.mempool_validation.PromotionStep){let _=kaspa.mempool_validation.review_archived_revalidation(s,t)}\n' > revalidationprobe/attempt.blood
"${BLOOD:-blood}" check revalidationprobe
probe_one(){
 local name="$1" expected="$2" code="$3"
 printf 'namespace external_archive_revalidation_probe\n%s\n' "$code" > revalidationprobe/attempt.blood
 if "${BLOOD:-blood}" check revalidationprobe > revalidationprobe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei "$expected" revalidationprobe.log >/dev/null || ! grep -F 'revalidationprobe/attempt.blood' revalidationprobe.log >/dev/null;then cat revalidationprobe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one private_raw_archive_issuer 'unbound_name: kaspa.mempool_validation|unbound_name.*rv_run|privacy_violation.*rv_run' 'pub fn attempt(s:kaspa.mempool_validation.RevalSchedule){let _=kaspa.mempool_validation.rv_run([],[],s,.ArchiveComparison)}'
probe_one private_proof_match 'unbound_name: kaspa.mempool_validation|unbound_name.*rv_proof_matches|privacy_violation.*rv_proof_matches' 'pub fn attempt(s:kaspa.mempool_validation.PromotionSession,t:kaspa.mempool_validation.PromotionStep){let _=kaspa.mempool_validation.rv_proof_matches(s,t)}'
probe_one sealed_promotion_head 'sealed_field_read' 'pub fn attempt(s:kaspa.mempool_validation.PromotionSession){let _=s.head.clone()}'
probe_one sealed_transition_next 'sealed_field_read' 'pub fn attempt(t:kaspa.mempool_validation.PromotionStep){let _=t.next.clone()}'
echo "4/4 external private review/opaque transition probes refused compilation"

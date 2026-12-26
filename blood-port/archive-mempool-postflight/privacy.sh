#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d mempool -a ! -e postflightprobe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood;rm -rf postflightprobe postflightprobe.log' EXIT
mkdir postflightprobe
cat > postflightprobe/package.blood <<'PKG'
Package{name:"external_archive_postflight_probe",src:".",caps:[],deps:[Dep{name:"kaspa_mempool_validation"}]}
PKG
sed -i 's/members:\[/members:["postflightprobe",/' workspace.blood
printf 'namespace external_archive_postflight_probe\npub fn positive(s:kaspa.mempool_validation.PromotionSession,raw:[u8]){let _=kaspa.mempool_validation.review_archived_postflight(s,raw,.High,true,.Allowed)}\n' > postflightprobe/attempt.blood
"${BLOOD:-blood}" check postflightprobe
probe_one(){
 local name="$1" expected="$2" code="$3"
 printf 'namespace external_archive_postflight_probe\n%s\n' "$code" > postflightprobe/attempt.blood
 if "${BLOOD:-blood}" check postflightprobe > postflightprobe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei "$expected" postflightprobe.log >/dev/null || ! grep -F 'postflightprobe/attempt.blood' postflightprobe.log >/dev/null;then cat postflightprobe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one private_original_projection 'unbound_name: kaspa.mempool_validation|unbound_name.*post_run|privacy_violation.*post_run' 'pub fn attempt(s:kaspa.mempool_validation.LifecycleReview,c:kaspa.mempool_validation.PostCandidate,l:kaspa.mempool_validation.PostLimits,o:kaspa.mempool_validation.PostOptions){let _=kaspa.mempool_validation.post_run(s,c,l,o)}'
probe_one private_scope_copy 'unbound_name: kaspa.mempool_validation|unbound_name.*post_control_copy|privacy_violation.*post_control_copy' 'pub fn attempt(s:kaspa.mempool_validation.LifecycleReview){let _=kaspa.mempool_validation.post_control_copy(s)}'
probe_one private_archive_root 'sealed_field_read' 'pub fn attempt(s:kaspa.mempool_validation.PromotionSession){let _=s.full.clone()}'
echo "3/3 external private archive projection and scope probes refused compilation"

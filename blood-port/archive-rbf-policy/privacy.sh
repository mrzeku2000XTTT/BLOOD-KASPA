#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d mempool -a ! -e rbfprobe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood; rm -rf rbfprobe rbfprobe.log' EXIT
mkdir rbfprobe
cat > rbfprobe/package.blood <<'PKG'
Package{name:"external_archive_rbf_probe",src:".",caps:[],deps:[Dep{name:"kaspa_mempool_validation"}]}
PKG
sed -i 's/members:\[/members:["rbfprobe",/' workspace.blood
probe_one(){
 local name="$1" code="$2"
 printf 'namespace external_archive_rbf_probe\n%s\n' "$code" > rbfprobe/attempt.blood
 if "${BLOOD:-blood}" check rbfprobe > rbfprobe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' rbfprobe.log >/dev/null || ! grep -F 'rbfprobe/attempt.blood' rbfprobe.log >/dev/null;then cat rbfprobe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one private_rbf_engine 'pub fn attempt(s:kaspa.mempool_validation.LifecycleReview,p:kaspa.mempool_validation.LifeEntry){let _=kaspa.mempool_validation.rbf_engine(s,p,.Allowed,true,[],true)}'
probe_one private_owner_scan 'pub fn attempt(s:kaspa.mempool_validation.LifecycleReview,p:kaspa.mempool_validation.LifeEntry){let _=kaspa.mempool_validation.rbf_owner_conflicts(s,p,[])}'
probe_one sealed_projection_state 'pub fn attempt(r:kaspa.mempool_validation.RbfReview)->kaspa.mempool_validation.LifecycleReview{r.next.clone()}'
probe_one sealed_archive_scope 'pub fn attempt(r:kaspa.mempool_validation.LifecycleReview)->kaspa.mempool_validation.PriorityScope{r.scope}'
echo "4/4 external RBF private engine/issuer probes refused compilation"

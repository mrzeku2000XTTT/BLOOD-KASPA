#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d mempool -a ! -e lifeprobe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood; rm -rf lifeprobe lifeprobe.log' EXIT
mkdir lifeprobe
cat > lifeprobe/package.blood <<'PKG'
Package{name:"external_archive_life_probe",src:".",caps:[],deps:[Dep{name:"kaspa_mempool_validation"}]}
PKG
sed -i 's/members:\[/members:["lifeprobe",/' workspace.blood
probe_one(){
 local name="$1" code="$2"
 printf 'namespace external_archive_life_probe\n%s\n' "$code" > lifeprobe/attempt.blood
 if "${BLOOD:-blood}" check lifeprobe > lifeprobe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' lifeprobe.log >/dev/null || ! grep -F 'lifeprobe/attempt.blood' lifeprobe.log >/dev/null;then cat lifeprobe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one private_lifecycle_issuer 'pub fn attempt(c:kaspa.mempool_validation.LifeConfig,k:kaspa.mempool_validation.LifeClock){let _=kaspa.mempool_validation.life_make(.Archived,.Some(688),[0u8;32],[],[],[],k,c)}'
probe_one sealed_projection 'pub fn attempt(s:kaspa.mempool_validation.LifecycleReview)->Vec<kaspa.mempool_validation.LifeEntry>{s.main.clone()}'
probe_one private_archive_entry 'pub fn attempt(c:kaspa.mempool_validation.Candidate,m:kaspa.mempool_validation.LifeMark){let _=kaspa.mempool_validation.archive_life_entry(c,.None,m)}'
probe_one sealed_scan_state 'pub fn attempt(s:kaspa.mempool_validation.LifeScan)->kaspa.mempool_validation.LifecycleReview{s.next.clone()}'
echo "4/4 external lifecycle scope/issuer probes refused compilation"

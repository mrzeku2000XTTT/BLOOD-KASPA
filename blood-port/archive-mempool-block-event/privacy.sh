#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d mempool -a ! -e blockeventprobe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood;rm -rf blockeventprobe blockeventprobe.log' EXIT
mkdir blockeventprobe
cat > blockeventprobe/package.blood <<'PKG'
Package{name:"external_archive_blockevent_probe",src:".",caps:[],deps:[Dep{name:"kaspa_mempool_validation"}]}
PKG
sed -i 's/members:\[/members:["blockeventprobe",/' workspace.blood
printf 'namespace external_archive_blockevent_probe\npub fn positive(s:kaspa.mempool_validation.PromotionSession,f:kaspa.mempool_validation.PromotionStep,b:kaspa.mempool_validation.PromotionStep,raw:[u8]){let _=kaspa.mempool_validation.review_archive_block_lifecycle(s,f,b,raw)}\n' > blockeventprobe/attempt.blood
"${BLOOD:-blood}" check blockeventprobe
probe_one(){
 local name="$1" expected="$2" code="$3"
 printf 'namespace external_archive_blockevent_probe\n%s\n' "$code" > blockeventprobe/attempt.blood
 if "${BLOOD:-blood}" check blockeventprobe > blockeventprobe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei "$expected" blockeventprobe.log >/dev/null || ! grep -F 'blockeventprobe/attempt.blood' blockeventprobe.log >/dev/null;then cat blockeventprobe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one private_archive_event 'unbound_name: kaspa.mempool_validation|unbound_name.*be_apply|privacy_violation.*be_apply' 'pub fn attempt(s:kaspa.mempool_validation.BlockEventModel){let _=kaspa.mempool_validation.be_apply(s,[],0)}'
probe_one private_archive_scope 'unbound_name: kaspa.mempool_validation|unbound_name.*be_arch_model|privacy_violation.*be_arch_model' 'pub fn attempt(s:kaspa.mempool_validation.PromotionSession){let _=kaspa.mempool_validation.be_arch_model(s)}'
probe_one sealed_event_cache 'sealed_field_read' 'pub fn attempt(s:kaspa.mempool_validation.BlockEventModel){let _=s.cache.clone()}'
probe_one sealed_event_next 'sealed_field_read' 'pub fn attempt(s:kaspa.mempool_validation.BlockNoticeReceipt){let _=s.next.clone()}'
echo "4/4 external private event/cache and archive scope probes refused compilation"

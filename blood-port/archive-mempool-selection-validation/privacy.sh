#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d mempool -a ! -e selectionprobe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood;rm -rf selectionprobe selectionprobe.log' EXIT
mkdir selectionprobe
cat > selectionprobe/package.blood <<'PKG'
Package{name:"external_archive_selection_probe",src:".",caps:[],deps:[Dep{name:"kaspa_mempool_validation"}]}
PKG
sed -i 's/members:\[/members:["selectionprobe",/' workspace.blood
printf 'namespace external_archive_selection_probe\npub fn positive(s:kaspa.mempool_validation.PromotionSession,b:kaspa.mempool_validation.PromotionStep){let _=kaspa.mempool_validation.review_archived_selection_reorg(s,b)}\n' > selectionprobe/attempt.blood
"${BLOOD:-blood}" check selectionprobe
probe_one(){
 local name="$1" expected="$2" code="$3"
 printf 'namespace external_archive_selection_probe\n%s\n' "$code" > selectionprobe/attempt.blood
 if "${BLOOD:-blood}" check selectionprobe > selectionprobe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei "$expected" selectionprobe.log >/dev/null || ! grep -F 'selectionprobe/attempt.blood' selectionprobe.log >/dev/null;then cat selectionprobe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one private_archive_executor 'unbound_name: kaspa.mempool_validation|unbound_name.*sa_review|privacy_violation.*sa_review' 'pub fn attempt(p:kaspa.mempool_validation.SequencePolicy){let _=kaspa.mempool_validation.sa_review([],[],p,[],5,.Archived)}'
probe_one private_archive_context 'unbound_name: kaspa.mempool_validation|unbound_name.*sa_archive_input|privacy_violation.*sa_archive_input' 'pub fn attempt(s:kaspa.mempool_validation.PromotionSession){let _=kaspa.mempool_validation.sa_archive_input(s,s)}'
probe_one sealed_session 'sealed_field_read' 'pub fn attempt(s:kaspa.mempool_validation.PromotionSession){let _=s.full.clone()}'
echo "3/3 external private archived selection and context probes refused compilation"

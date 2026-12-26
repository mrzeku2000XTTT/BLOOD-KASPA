#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d mempool -a ! -e promoprobe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood; rm -rf promoprobe promoprobe.log' EXIT
mkdir promoprobe
cat > promoprobe/package.blood <<'PKG'
Package{name:"external_archive_promotion_probe",src:".",caps:[],deps:[Dep{name:"kaspa_mempool_validation"},Dep{name:"kaspa_utxo_state"},Dep{name:"kaspa_historical_indexed_state_replay"}]}
PKG
sed -i 's/members:\[/members:["promoprobe",/' workspace.blood
printf 'namespace external_archive_promotion_probe\npub fn positive(s:kaspa.mempool_validation.PromotionSession)->Result<kaspa.mempool_validation.PromotionReport,kaspa.mempool_validation.PromotionError>{kaspa.mempool_validation.inspect_promotion(s)}\n' > promoprobe/attempt.blood
"${BLOOD:-blood}" check promoprobe
probe_one(){
 local name="$1" expected="$2" code="$3"
 printf 'namespace external_archive_promotion_probe\n%s\n' "$code" > promoprobe/attempt.blood
 if "${BLOOD:-blood}" check promoprobe > promoprobe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei "$expected" promoprobe.log >/dev/null || ! grep -F 'promoprobe/attempt.blood' promoprobe.log >/dev/null;then cat promoprobe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one sealed_head 'sealed_field_read.*revision|sealed_field_read' 'pub fn attempt(s:kaspa.mempool_validation.PromotionSession)->u64{s.revision}'
probe_one sealed_transition 'sealed_field_read.*next|sealed_field_read' 'pub fn attempt(s:kaspa.mempool_validation.PromotionStep)->kaspa.mempool_validation.PromotionSession{s.next.clone()}'
probe_one private_state_delta_kernel 'unbound_name.*promo_apply|privacy_violation.*promo_apply' 'pub fn attempt(){let m:std.BTreeMap<Vec<u8>,kaspa.utxostate.Record>=std.BTreeMap.new();let _=kaspa.mempool_validation.promo_apply(mut m,kaspa.utxostate.Diff{add:[],remove:[]})}'
probe_one private_session_recheck 'unbound_name.*promo_step|privacy_violation.*promo_step' 'pub fn attempt(s:kaspa.mempool_validation.PromotionSession,b:kaspa.historical_indexed.Bound,p:kaspa.historical_indexed.ChildProof){let _=kaspa.mempool_validation.promo_step(s,b,p,[],.Forward)}'
echo "4/4 external promotion private issuer/transition probes refused compilation"

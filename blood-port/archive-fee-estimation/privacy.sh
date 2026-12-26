#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d mempool -a ! -e feeprobe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood; rm -rf feeprobe feeprobe.log' EXIT
mkdir feeprobe
cat > feeprobe/package.blood <<'PKG'
Package{name:"external_archive_fee_probe",src:".",caps:[],deps:[Dep{name:"kaspa_mempool_validation"}]}
PKG
sed -i 's/members:\[/members:["feeprobe",/' workspace.blood
probe_one(){
 local name="$1" code="$2"
 printf 'namespace external_archive_fee_probe\n%s\n' "$code" > feeprobe/attempt.blood
 if "${BLOOD:-blood}" check feeprobe > feeprobe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' feeprobe.log >/dev/null || ! grep -F 'feeprobe/attempt.blood' feeprobe.log >/dev/null;then cat feeprobe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one private_scope_issuer 'pub fn attempt(){let _=kaspa.mempool_validation.fee_review_internal([],2036.0,kaspa.mempool_validation.FeeReviewArgs{bps:1,block_mass:500000,minimum_fee_per_kg:100000},.Archived,.Some(688),[0u8;32])}'
probe_one sealed_archive_roster 'pub fn attempt(p:kaspa.mempool_validation.ArchivePriority)->Vec<kaspa.mempool_validation.PriorityItem>{p.items.clone()}'
probe_one private_rpc_payload_encoder 'pub fn attempt(r:kaspa.mempool_validation.FeeEstimateReview)->Vec<u8>{kaspa.mempool_validation.fee_wire_message(r)}'
echo "3/3 external fee archive scope/encoder probes refused compilation"

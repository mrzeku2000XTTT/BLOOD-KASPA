#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
p="$here/.."
python3 "$p/historical-indexed-state-replay/materialize.py"
python3 "$p/tn10-transaction-evidence/materialize.py"
python3 "$here/materialize.py"
python3 "$here/generate_vectors.py" --check
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-mempool-validation.XXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT
mkdir -p "$scratch"/{mempool,availability,indexed,txevidence,bundle,header,body,txcodec,merkle,blockbody,isolation,context,mass,digest,verification,sigcontext,script,utxo,commitment}
cp "$here"/*.blood "$scratch/mempool/"
cp "$p/utxo-availability-evidence/"{package,availability}.blood "$scratch/availability/"
cp "$p/historical-indexed-state-replay/"{package,index,replay,archive_roster}.blood "$scratch/indexed/"
cp "$p/tn10-transaction-evidence/"{package,evidence}.blood "$scratch/txevidence/"
for n in header hash parse; do cmp "$p/tn10-header-bundle-context/$n.blood" "$p/core-workspace/header/$n.blood"; done
cp "$p/tn10-header-bundle-context/"{bundle,candidate,check,daa,isolation,pow,target,tn10_isolation,work}.blood "$scratch/bundle/"
cat > "$scratch/bundle/package.blood" <<'EOF'
Package {name:"kaspa_tn10_header_bundle_context",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"}]}
EOF
cp "$p/core-workspace/header/"{package,header,hash,parse}.blood "$scratch/header/"
cp "$p/core-workspace/body/"{package,parse}.blood "$scratch/body/"
cp "$p/core-workspace/txcodec/"{package,tx,blake2,blake3}.blood "$scratch/txcodec/"
cp "$p/core-workspace/merkle/"{package,branch,tree}.blood "$scratch/merkle/"
cp "$p/block-body-validation/"{package,body_isolation}.blood "$scratch/blockbody/"
cp "$p/transaction-validation/"{package,validation}.blood "$scratch/isolation/"
cp "$p/transaction-context-validation/"{package,contextual}.blood "$scratch/context/"
cp "$p/storage-mass/"{package,mass}.blood "$scratch/mass/"
cp "$p/script-crypto/"{package,hash_ops,sighash}.blood "$scratch/digest/"
cp "$p/signature-verification/"{package,verify}.blood "$scratch/verification/"
cp "$p/script-signature-context/"{package,context}.blood "$scratch/sigcontext/"
cp "$p/script-validation/"{package,script}.blood "$scratch/script/"
cp "$p/utxo-state/"{package,state}.blood "$scratch/utxo/"
cp "$p/utxo-commitment/"{package,commitment}.blood "$scratch/commitment/"
cat > "$scratch/workspace.blood" <<'EOF'
Workspace {members:["mempool","availability","indexed","txevidence","bundle","header","body","txcodec","merkle","blockbody","isolation","context","mass","digest","verification","sigcontext","script","utxo","commitment"],toolchain:"0.0.22"}
EOF
cd "$scratch"
export BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
if [[ ${1:-} == --probe-visibility ]];then
 # Separate compile-only malicious caller package; never execute.
 mkdir probe
 cat > probe/package.blood <<'EOF'
Package {name:"external_authority_probe",src:".",caps:[],deps:[Dep{name:"kaspa_mempool_validation"},Dep{name:"kaspa_utxo_availability_evidence"},Dep{name:"kaspa_tn10_transaction_evidence"},Dep{name:"kaspa_historical_indexed_state_replay"}]}
EOF
 sed -i 's/members:\[/members:["probe",/' workspace.blood
 probe_one() {
   local name="$1" code="$2"
   printf 'namespace external_probe\n%s\n' "$code" > probe/attempt.blood
   if blood check > attempt.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
   if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' attempt.log >/dev/null || ! grep -F 'probe/attempt.blood' attempt.log >/dev/null;then cat attempt.log;exit 1;fi
   echo "$name: refused";cat attempt.log
 }
 probe_one private_current_anchor 'pub fn attempt(r:kaspa.tn10_tx_evidence.TxReport){ let _=kaspa.utxo_availability.current_from_report(r) }'
 probe_one private_producer_body 'pub fn attempt(b:kaspa.tn10_tx_evidence.Body){ let _=kaspa.tn10_tx_evidence.checked(b,[0u8;32]) }'
 probe_one private_archive_validation 'pub fn attempt(c:kaspa.mempool_validation.Candidate,b:kaspa.historical_indexed.Bound,s:kaspa.utxo_availability.FullState,p:kaspa.mempool_validation.Policy){ let _=kaspa.mempool_validation.validate_fixture(c,b,s,p) }'
 probe_one opaque_anchor_constructor 'pub fn attempt()->kaspa.utxo_availability.Anchor{kaspa.utxo_availability.Anchor{scope:.ArchiveFixtureRoot,row:1,id:.None,root:[0u8;32],daa:0,expected_count:.None,current_tx:.None,current_full:.None}}'
 probe_one opaque_fullstate_constructor 'pub fn attempt(a:kaspa.utxo_availability.Anchor)->kaspa.utxo_availability.FullState{kaspa.utxo_availability.FullState{anchor:a,index:std.BTreeMap.new(),bytes:0}}'
 probe_one opaque_anchor_field 'pub fn attempt(a:kaspa.utxo_availability.Anchor)->u64{a.row}'
 probe_one opaque_fullstate_field 'pub fn attempt(s:kaspa.utxo_availability.FullState)->u64{s.bytes}'
 probe_one opaque_capture_field 'pub fn attempt(c:kaspa.tn10_tx_evidence.Capture)->u64{c.input_refs}'
 probe_one opaque_candidate_field 'pub fn attempt(c:kaspa.mempool_validation.Candidate)->u64{c.compute}'
 probe_one opaque_pool_field 'pub fn attempt(p:kaspa.mempool_validation.Pool)->u64{p.bytes}'
 echo 'All 10 external authority bypass probes refused compilation.'
 exit
fi
if [[ ${1:-} != --native-only ]];then
 blood check
 blood lint
 blood test --engine vm --all-reaching --timeout 180
fi
if [[ ${1:-} == --native || ${1:-} == --native-only ]];then
 cp "$here/native-full-tests.blood.native" "$scratch/mempool/native-full-tests.blood"
 blood check
 blood lint
 blood test --engine native --all-reaching --timeout 180
fi

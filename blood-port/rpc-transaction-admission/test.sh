#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
p="$here/.."
python3 "$p/historical-indexed-state-replay/materialize.py"
python3 "$p/tn10-transaction-evidence/materialize.py"
python3 "$p/mempool-validation/materialize.py"
python3 "$here/materialize.py"
if [[ -f "$here/generate_vectors.py" ]];then python3 "$here/generate_vectors.py" --check;fi
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-rpc-transaction-admission.XXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT
mkdir -p "$scratch"/{rpc,mempool,availability,indexed,txevidence,bundle,header,body,txcodec,merkle,blockbody,isolation,context,mass,digest,verification,sigcontext,script,utxo,commitment}
cp "$here"/*.blood "$scratch/rpc/"
cp "$p/mempool-validation/"{package,mempool,policy}.blood "$scratch/mempool/"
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
Workspace {members:["rpc","mempool","availability","indexed","txevidence","bundle","header","body","txcodec","merkle","blockbody","isolation","context","mass","digest","verification","sigcontext","script","utxo","commitment"],toolchain:"0.0.22"}
EOF
cd "$scratch"
export BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
if [[ ${1:-} == --probe-visibility ]];then
 mkdir probe
 cat > probe/package.blood <<'EOF'
Package {name:"rpc_draft_external_probe",src:".",caps:[],deps:[Dep{name:"kaspa_rpc_transaction_admission"},Dep{name:"kaspa_mempool_validation"},Dep{name:"kaspa_txcodec"}]}
EOF
 sed -i 's/members:\[/members:["probe",/' workspace.blood
 probe_one() {
 local name="$1" code="$2"
 printf 'namespace outside_rpc_draft\n%s\n' "$code" > probe/attempt.blood
 if blood check > attempt.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' attempt.log >/dev/null || ! grep -F 'probe/attempt.blood' attempt.log >/dev/null;then cat attempt.log;exit 1;fi
 echo "$name: refused";cat attempt.log
 }
 probe_one opaque_draft_field 'pub fn attempt(d:kaspa.rpc_transaction_admission.Draft)->u64{d.raw.len()}'
 probe_one opaque_graph_field 'pub fn attempt(g:kaspa.rpc_transaction_admission.Graph)->u64{g.bytes}'
 probe_one opaque_evaluation_pool 'pub fn attempt(e:kaspa.rpc_transaction_admission.FixtureEvaluation)->kaspa.mempool_validation.Pool{e.pool}'
 probe_one private_draft_issuer 'pub fn attempt(t:kaspa.txlab.Tx,c:kaspa.mempool_validation.Candidate)->kaspa.rpc_transaction_admission.Draft{kaspa.rpc_transaction_admission.Draft{tx:t,candidate:c,raw:[],witness:.PresentUnverified}}'
 probe_one private_graph_issuer 'pub fn attempt()->kaspa.rpc_transaction_admission.Graph{kaspa.rpc_transaction_admission.Graph{entries:std.BTreeMap.new(),owners:std.BTreeMap.new(),bytes:0}}'
 probe_one private_decoder_helper 'pub fn attempt(a:[u8]){let _=kaspa.rpc_transaction_admission.input(a)}'
 echo 'All 6 external privacy bypass probes refused compilation.'
 exit
fi
if [[ ${1:-} != --native-only ]];then
 blood check
 blood lint
 blood test --engine vm --all-reaching --timeout 180
fi
if [[ ${1:-} == --native || ${1:-} == --native-only ]];then
 if [[ -f "$here/native-full-tests.blood.native" ]];then cp "$here/native-full-tests.blood.native" "$scratch/rpc/native-full-tests.blood";fi
 blood check
 blood lint
 blood test --engine native --all-reaching --timeout 180
fi

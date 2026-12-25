#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
p="$here/.."
python3 "$p/historical-indexed-state-replay/materialize.py"
python3 "$p/tn10-transaction-evidence/materialize.py"
python3 "$p/mempool-validation/materialize.py"
if [[ -f "$here/materialize.py" ]];then python3 "$here/materialize.py";fi
if [[ -f "$here/generate_vectors.py" ]];then python3 "$here/generate_vectors.py" --check;fi
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-wallet-readonly-context.XXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT
mkdir -p "$scratch"/{wallet,address,availability,indexed,txevidence,bundle,header,body,txcodec,merkle,blockbody,isolation,context,mass,digest,verification,sigcontext,script,utxo,commitment}
cp "$here"/*.blood "$scratch/wallet/"
cp "$p/core-workspace/address/"{package,address}.blood "$scratch/address/"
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
Workspace {members:["wallet","address","availability","indexed","txevidence","bundle","header","body","txcodec","merkle","blockbody","isolation","context","mass","digest","verification","sigcontext","script","utxo","commitment"],toolchain:"0.0.22"}
EOF
cd "$scratch"
export BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
if [[ ${1:-} == --probe-visibility ]];then
 mkdir probe
 cat > probe/package.blood <<'EOF'
Package {name:"wallet_external_probe",src:".",caps:[],deps:[Dep{name:"kaspa_wallet_readonly_context"},Dep{name:"kaspa_utxo_state"}]}
EOF
 sed -i 's/members:\[/members:["probe",/' workspace.blood
 probe_one() {
 local name="$1" code="$2"
 printf 'namespace outside_wallet\n%s\n' "$code" > probe/attempt.blood
 if blood check > attempt.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' attempt.log >/dev/null || ! grep -F 'probe/attempt.blood' attempt.log >/dev/null;then cat attempt.log;exit 1;fi
 echo "$name: refused";cat attempt.log
 }
 probe_one opaque_snapshot_field 'pub fn attempt(s:kaspa.wallet_readonly.Snapshot)->u64{s.row}'
 probe_one private_snapshot_issuer 'pub fn attempt()->kaspa.wallet_readonly.Snapshot{kaspa.wallet_readonly.Snapshot{row:0,root:[],daa:0,network:.Devnet,wallet_params:kaspa.wallet_readonly.parameters(.Devnet),watches:[],total:kaspa.wallet_readonly.zero()}}'
 probe_one private_balance_increment 'pub fn attempt(mut b:kaspa.wallet_readonly.Balance,r:kaspa.utxostate.Record){let _=kaspa.wallet_readonly.increment(mut b,kaspa.wallet_readonly.parameters(.Devnet),0,r)}'
 echo 'All 3 external privacy bypass probes refused compilation.'
 exit
fi
if [[ ${1:-} != --native-only ]];then
 blood check
 blood lint
 blood test --engine vm --all-reaching --timeout 180
fi
if [[ ${1:-} == --native || ${1:-} == --native-only ]];then
 if [[ -f "$here/native-full-tests.blood.native" ]];then cp "$here/native-full-tests.blood.native" "$scratch/wallet/native-full-tests.blood";fi
 blood check
 blood lint
 blood test --engine native --all-reaching --timeout 180
fi

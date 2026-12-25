#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
p="$here/.."
python3 "$p/historical-indexed-state-replay/materialize.py"
python3 "$p/tn10-transaction-evidence/materialize.py"
python3 "$here/materialize.py"
python3 "$here/generate_vectors.py" --check
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-utxo-availability.XXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT
mkdir -p "$scratch"/{availability,indexed,txevidence,bundle,header,body,txcodec,merkle,blockbody,isolation,context,mass,digest,verification,sigcontext,utxo,commitment}
cp "$here"/*.blood "$scratch/availability/"
cp "$p/historical-indexed-state-replay/"{package,index,replay,archive_roster}.blood "$scratch/indexed/"
cp "$p/tn10-transaction-evidence/"{package,evidence}.blood "$scratch/txevidence/"
# Bundle's three header files are byte-identical to canonical core parser;
# use one namespace implementation and add staged dependency only.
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
cp "$p/utxo-state/"{package,state}.blood "$scratch/utxo/"
cp "$p/utxo-commitment/"{package,commitment}.blood "$scratch/commitment/"
cat > "$scratch/workspace.blood" <<'EOF'
Workspace {members:["availability","indexed","txevidence","bundle","header","body","txcodec","merkle","blockbody","isolation","context","mass","digest","verification","sigcontext","utxo","commitment"],toolchain:"0.0.22"}
EOF
cd "$scratch"
export BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
if [[ ${1:-} != --native-only ]];then
 blood check
 blood lint
 blood test --engine vm --all-reaching --timeout 180
fi
if [[ ${1:-} == --native || ${1:-} == --native-only ]];then
 cp "$here/native-full-tests.blood.native" "$scratch/availability/native-full-tests.blood"
 blood check
 blood lint
 blood test --engine native --all-reaching --timeout 180
fi

#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
p="$here/.."
python3 "$here/materialize.py"
python3 "$here/generate_vectors.py" --check
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-tn10-evidence.XXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT
mkdir -p "$scratch"/{evidence,bundle,body,txcodec,merkle,blockbody,isolation,mass,digest,verification}
cp "$here"/*.blood "$scratch/evidence/"
cp "$p/tn10-header-bundle-context/"{package,bundle,candidate,check,daa,hash,header,isolation,parse,pow,target,tn10_isolation,work}.blood "$scratch/bundle/"
cp "$p/core-workspace/body/"{package,parse}.blood "$scratch/body/"
cp "$p/core-workspace/txcodec/"{package,tx,blake2,blake3}.blood "$scratch/txcodec/"
cp "$p/core-workspace/merkle/"{package,branch,tree}.blood "$scratch/merkle/"
cp "$p/block-body-validation/"{package,body_isolation}.blood "$scratch/blockbody/"
cp "$p/transaction-validation/"{package,validation}.blood "$scratch/isolation/"
cp "$p/storage-mass/"{package,mass}.blood "$scratch/mass/"
cp "$p/script-crypto/"{package,hash_ops,sighash}.blood "$scratch/digest/"
cp "$p/signature-verification/"{package,verify}.blood "$scratch/verification/"
cat > "$scratch/workspace.blood" <<'EOF'
Workspace {members:["evidence","bundle","body","txcodec","merkle","blockbody","isolation","mass","digest","verification"],toolchain:"0.0.22"}
EOF
cd "$scratch"
export BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
if [[ ${1:-} != --native-only ]];then
 blood check
 blood lint
 blood test --engine vm --all-reaching --timeout 180
fi
if [[ ${1:-} == --native || ${1:-} == --native-only ]];then
 cp "$here/native-full-tests.blood.native" "$scratch/evidence/native-full-tests.blood"
 blood check
 blood lint
 blood test --engine native --all-reaching --timeout 180
fi

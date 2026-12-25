#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-historical-tx.XXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT
python3 "$here/generate_vectors.py" --check
mkdir "$scratch"/{history,header,body,txcodec,merkle,blockbody,isolation,context,mass,digest,verification,sigcontext,utxo,commitment}
cp "$here"/*.blood "$scratch/history/"
cp "$here"/../core-workspace/header/{package,header,hash,parse}.blood "$scratch/header/"
cp "$here"/../core-workspace/body/{package,parse}.blood "$scratch/body/"
cp "$here"/../core-workspace/txcodec/{package,tx,blake2,blake3}.blood "$scratch/txcodec/"
cp "$here"/../core-workspace/merkle/{package,branch,tree}.blood "$scratch/merkle/"
cp "$here"/../block-body-validation/{package,body_isolation}.blood "$scratch/blockbody/"
cp "$here"/../transaction-validation/{package,validation}.blood "$scratch/isolation/"
cp "$here"/../transaction-context-validation/{package,contextual}.blood "$scratch/context/"
cp "$here"/../storage-mass/{package,mass}.blood "$scratch/mass/"
cp "$here"/../script-crypto/{package,hash_ops,sighash}.blood "$scratch/digest/"
cp "$here"/../signature-verification/{package,verify}.blood "$scratch/verification/"
cp "$here"/../script-signature-context/{package,context}.blood "$scratch/sigcontext/"
cp "$here"/../utxo-state/{package,state}.blood "$scratch/utxo/"
cp "$here"/../utxo-commitment/{package,commitment}.blood "$scratch/commitment/"
cat > "$scratch/workspace.blood" <<'MANIFEST'
Workspace {members:["history","header","body","txcodec","merkle","blockbody","isolation","context","mass","digest","verification","sigcontext","utxo","commitment"],toolchain:"0.0.22"}
MANIFEST
cd "$scratch"
export BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
if [[ ${1:-} == --probe-vm-full ]];then
    cp "$here/native-full-tests.blood.native" "$scratch/history/native-full-tests.blood"
    cp "$here/native-boundary-tests.blood.native" "$scratch/history/native-boundary-tests.blood"
    blood test --engine vm -k "native custom complete path and child acceptance"
    exit
fi
if [[ ${1:-} != --native-only ]];then
    blood check
    blood lint
    blood test --engine vm --all-reaching
fi
if [[ ${1:-} == --native || ${1:-} == --native-only ]];then
    cp "$here/native-full-tests.blood.native" "$scratch/history/native-full-tests.blood"
    cp "$here/native-boundary-tests.blood.native" "$scratch/history/native-boundary-tests.blood"
    blood check
    blood lint
    blood test --engine native --all-reaching
fi

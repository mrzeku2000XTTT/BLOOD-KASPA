#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-acceptance.XXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT
python3 "$here/generate_vectors.py" --check
mkdir "$scratch"/{acceptance,general,cov,v1,context,isolation,mass,digest,verification,sigcontext,script,utxo,commitment,codec}
cp "$here"/*.blood "$scratch/acceptance/"
cp "$here"/../general-script-execution/{package,general}.blood "$scratch/general/"
cp "$here"/../covenant-context/{package,covenant}.blood "$scratch/cov/"
cp "$here"/../script-v1-context/{package,v1_context}.blood "$scratch/v1/"
cp "$here"/../transaction-context-validation/{package,contextual}.blood "$scratch/context/"
cp "$here"/../transaction-validation/{package,validation}.blood "$scratch/isolation/"
cp "$here"/../storage-mass/{package,mass}.blood "$scratch/mass/"
cp "$here"/../script-crypto/{package,hash_ops,sighash}.blood "$scratch/digest/"
cp "$here"/../signature-verification/{package,verify}.blood "$scratch/verification/"
cp "$here"/../script-signature-context/{package,context}.blood "$scratch/sigcontext/"
cp "$here"/../script-validation/{package,script}.blood "$scratch/script/"
cp "$here"/../utxo-state/{package,state}.blood "$scratch/utxo/"
cp "$here"/../utxo-commitment/{package,commitment}.blood "$scratch/commitment/"
cp "$here"/../transaction-codec/{package,tx,blake2,blake3}.blood "$scratch/codec/"
cat > "$scratch/workspace.blood" <<'MANIFEST'
Workspace {members:["acceptance","general","cov","v1","context","isolation","mass","digest","verification","sigcontext","script","utxo","commitment","codec"],toolchain:"0.0.22"}
MANIFEST
cd "$scratch"
export BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
if [[ ${1:-} == --probe-vm-full ]];then
    cp "$here/native-full-tests.blood.native" "$scratch/acceptance/native-full-tests.blood"
    blood test --engine vm -k "native commitment and four real multisig attempts"
    exit
fi
if [[ ${1:-} != --native-only ]];then
    blood check
    blood lint
    blood test --engine vm --all-reaching
fi
if [[ ${1:-} == --native || ${1:-} == --native-only ]];then
    cp "$here/native-full-tests.blood.native" "$scratch/acceptance/native-full-tests.blood"
    blood check
    blood lint
    blood test --engine native --all-reaching
fi

#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-p2sh.XXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT
python3 "$here/generate_vectors.py" --check
mkdir "$scratch"/{p2sh,context,isolation,mass,digest,verification,sigcontext,script}
cp "$here"/*.blood "$scratch/p2sh/"
cp "$here"/../transaction-context-validation/{package,contextual}.blood "$scratch/context/"
cp "$here"/../transaction-validation/{package,validation}.blood "$scratch/isolation/"
cp "$here"/../storage-mass/{package,mass}.blood "$scratch/mass/"
cp "$here"/../script-crypto/{package,hash_ops,sighash}.blood "$scratch/digest/"
cp "$here"/../signature-verification/{package,verify}.blood "$scratch/verification/"
cp "$here"/../script-signature-context/{package,context}.blood "$scratch/sigcontext/"
cp "$here"/../script-validation/{package,script}.blood "$scratch/script/"
cat > "$scratch/workspace.blood" <<'MANIFEST'
Workspace {members:["p2sh","context","isolation","mass","digest","verification","sigcontext","script"],toolchain:"0.0.22"}
MANIFEST
cd "$scratch"
export BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
if [[ ${1:-} == --probe-vm-full ]];then
    cp "$here/native-full-tests.blood.native" "$scratch/p2sh/native_full_tests.blood"
    blood test --engine vm -k "native upstream full positive"
    exit
fi
if [[ ${1:-} != --native-only ]];then
    blood check
    blood lint
    blood test --engine vm --all-reaching
fi
if [[ ${1:-} == --native || ${1:-} == --native-only ]];then
    cp "$here/native-full-tests.blood.native" "$scratch/p2sh/native_full_tests.blood"
    blood check
    blood lint
    blood test --engine native --all-reaching
fi

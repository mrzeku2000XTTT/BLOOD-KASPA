#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-covenant-exec.XXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT
python3 "$here/generate_vectors.py" --check
mkdir "$scratch"/{exec,cov,v1,context,isolation,mass,digest,verification,sigcontext,script}
cp "$here"/*.blood "$scratch/exec/"
cp "$here"/../covenant-context/{package,covenant}.blood "$scratch/cov/"
cp "$here"/../script-v1-context/{package,v1_context}.blood "$scratch/v1/"
cp "$here"/../transaction-context-validation/{package,contextual}.blood "$scratch/context/"
cp "$here"/../transaction-validation/{package,validation}.blood "$scratch/isolation/"
cp "$here"/../storage-mass/{package,mass}.blood "$scratch/mass/"
cp "$here"/../script-crypto/{package,hash_ops,sighash}.blood "$scratch/digest/"
cp "$here"/../signature-verification/{package,verify}.blood "$scratch/verification/"
cp "$here"/../script-signature-context/{package,context}.blood "$scratch/sigcontext/"
cp "$here"/../script-validation/{package,script}.blood "$scratch/script/"
cat > "$scratch/workspace.blood" <<'MANIFEST'
Workspace {members:["exec","cov","v1","context","isolation","mass","digest","verification","sigcontext","script"],toolchain:"0.0.22"}
MANIFEST
cd "$scratch"
export BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
blood check
blood lint
blood test --engine vm --all-reaching
if [[ ${1:-} == --native ]];then blood test --engine native --all-reaching;fi

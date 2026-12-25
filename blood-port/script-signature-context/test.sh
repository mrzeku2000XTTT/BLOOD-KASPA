#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-sigcontext.XXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT
python3 "$here/generate_vectors.py" --check
mkdir "$scratch/context" "$scratch/digest" "$scratch/verification"
cp "$here"/*.blood "$scratch/context/"
cp "$here"/../script-crypto/{package,hash_ops,sighash}.blood "$scratch/digest/"
cp "$here"/../signature-verification/{package,verify}.blood "$scratch/verification/"
cat >"$scratch/workspace.blood" <<'MANIFEST'
Workspace { members: ["context","digest","verification"], toolchain: "0.0.22" }
MANIFEST
cd "$scratch"
export BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
blood check
blood lint
blood test --engine vm --all-reaching
if [[ ${1:-} == --native ]]; then
    blood test --engine native --all-reaching
fi

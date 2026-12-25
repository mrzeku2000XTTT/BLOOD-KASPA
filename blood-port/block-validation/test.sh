#!/usr/bin/env bash
set -euo pipefail
# Stage exactly the existing canonical packages in an isolated workspace.
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-block-isolation.XXXXXX")"
echo "Isolation source-only test workspace: $scratch"
mkdir -p "$scratch/header" "$scratch/pow" "$scratch/block-validation"
cp "$here"/../core-workspace/header/{package,header,hash,parse}.blood "$scratch/header/"
cp "$here"/../core-workspace/pow/{package,pow,target}.blood "$scratch/pow/"
cp "$here"/*.blood "$scratch/block-validation/"
printf 'Workspace { members: ["header", "pow", "block-validation"], toolchain: "0.0.22" }\n' > "$scratch/workspace.blood"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
(
 cd "$scratch"
 blood check
 blood test --engine vm
 blood test --engine native --dev
 blood test --engine native --release
 blood lint
)

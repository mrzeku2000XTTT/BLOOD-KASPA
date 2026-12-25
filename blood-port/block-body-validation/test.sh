#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-body-isolation.XXXXXX")"
echo "Body isolation source-only test workspace: $scratch"
mkdir -p "$scratch/"{body,txcodec,merkle,transaction-validation,block-body-validation}
cp "$here"/../core-workspace/body/{package,parse}.blood "$scratch/body/"
cp "$here"/../core-workspace/txcodec/{package,tx,blake2,blake3}.blood "$scratch/txcodec/"
cp "$here"/../core-workspace/merkle/{package,branch,tree}.blood "$scratch/merkle/"
cp "$here"/../transaction-validation/{package,validation}.blood "$scratch/transaction-validation/"
cp "$here"/*.blood "$scratch/block-body-validation/"
printf 'Workspace { members: ["body", "txcodec", "merkle", "transaction-validation", "block-body-validation"], toolchain: "0.0.22" }\n' > "$scratch/workspace.blood"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
( cd "$scratch"; blood check; blood test --engine vm; blood test --engine native --dev; blood test --engine native --release; blood lint )

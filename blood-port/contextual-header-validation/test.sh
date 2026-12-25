#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-context-header.XXXXXX")"
echo "Context header source-only test workspace: $scratch"
mkdir -p "$scratch/"{header,reachability,order,ghostdag,contextual-header-validation}
cp "$here"/../core-workspace/header/{package,header,hash,parse}.blood "$scratch/header/"
# Pin from workspace instead of standalone package-level toolchain inside member.
sed '/toolchain:/d' "$here"/../reachability/package.blood > "$scratch/reachability/package.blood"
cp "$here"/../reachability/reachability.blood "$scratch/reachability/"
cp "$here"/../selected-parent-order/{package,order}.blood "$scratch/order/"
cp "$here"/../core-workspace/ghostdag/{package,coloring}.blood "$scratch/ghostdag/"
cp "$here"/*.blood "$scratch/contextual-header-validation/"
printf 'Workspace { members: ["header", "reachability", "order", "ghostdag", "contextual-header-validation"], toolchain: "0.0.22" }\n' > "$scratch/workspace.blood"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
( cd "$scratch"; blood check; blood test --engine vm; blood test --engine native --dev; blood test --engine native --release; blood lint )

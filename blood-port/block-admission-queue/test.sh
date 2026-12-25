#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-block-queue.XXXXXX")"
echo "Block queue source-only test workspace: $scratch"
mkdir -p "$scratch/"{header,pow,isolation,context,reachability,order,ghostdag,work,daa,pipeline,body,txcodec,merkle,transaction-validation,block-body-validation,admission,queue}
cp "$here"/../core-workspace/header/{package,header,hash,parse}.blood "$scratch/header/"
cp "$here"/../core-workspace/pow/{package,pow,target}.blood "$scratch/pow/"
cp "$here"/../block-validation/{package,isolation}.blood "$scratch/isolation/"
sed '/test_deps:/d' "$here"/../contextual-header-validation/package.blood > "$scratch/context/package.blood"
cp "$here"/../contextual-header-validation/context.blood "$scratch/context/"
sed '/toolchain:/d' "$here"/../reachability/package.blood > "$scratch/reachability/package.blood"
cp "$here"/../reachability/reachability.blood "$scratch/reachability/"
cp "$here"/../selected-parent-order/{package,order}.blood "$scratch/order/"
cp "$here"/../core-workspace/ghostdag/{package,coloring}.blood "$scratch/ghostdag/"
cp "$here"/../block-work/{package,work}.blood "$scratch/work/"
# Both prior packages contain byte-identical target helpers. Use the single
# existing PoW dependency implementation in this staged combined workspace.
cmp "$here"/../daa-consensus-check/target.blood "$here"/../core-workspace/pow/target.blood
sed '/caps: \[\]/a\  deps: [Dep {name:"kaspa_pow"}]' "$here"/../daa-consensus-check/package.blood > "$scratch/daa/package.blood"
cp "$here"/../daa-consensus-check/{check,daa,candidate}.blood "$scratch/daa/"
cp "$here"/../header-consensus-pipeline/{package,pipeline}.blood "$scratch/pipeline/"
cp "$here"/../core-workspace/body/{package,parse}.blood "$scratch/body/"
cp "$here"/../core-workspace/txcodec/{package,tx,blake2,blake3}.blood "$scratch/txcodec/"
cp "$here"/../core-workspace/merkle/{package,branch,tree}.blood "$scratch/merkle/"
cp "$here"/../transaction-validation/{package,validation}.blood "$scratch/transaction-validation/"
cp "$here"/../block-body-validation/{package,body_isolation}.blood "$scratch/block-body-validation/"
cp "$here"/../block-admission-pipeline/admission.blood "$scratch/admission/"
# Existing admission tests not copied into the common queue workspace.
sed '/test_deps:/,$d' "$here"/../block-admission-pipeline/package.blood > "$scratch/admission/package.blood"
printf '}
' >> "$scratch/admission/package.blood"
cp "$here"/*.blood "$scratch/queue/"
printf 'Workspace { members: ["header","pow","isolation","context","reachability","order","ghostdag","work","daa","pipeline","body","txcodec","merkle","transaction-validation","block-body-validation","admission","queue"], toolchain:"0.0.22" }\n' > "$scratch/workspace.blood"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
(cd "$scratch"; blood check; blood test --engine vm; blood test --engine native --dev; blood test --engine native --release; blood lint)

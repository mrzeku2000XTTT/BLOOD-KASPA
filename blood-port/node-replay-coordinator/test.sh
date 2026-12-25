#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-node-coordinator.XXXXXX")"
echo "Offline node coordinator source-only test workspace: $scratch"
mkdir -p "$scratch/"{header,pow,isolation,context,reachability,order,ghostdag,work,daa,pipeline,body,txcodec,merkle,transaction-validation,block-body-validation,admission,queue,wire-body,wire-header,accepted,utxo,mass,digest,signature,sigcontext,txcontext,orchestrator,commitment,driver,chain,persistence,storage-codec,storage-value,utxo-persistence,storage-revision-replay,storage-journal,journal-state-replay,service,plan,coordinator}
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
sed '/test_deps:/,$d' "$here"/../block-admission-queue/package.blood > "$scratch/queue/package.blood"
printf '}
' >> "$scratch/queue/package.blood"
cp "$here"/../block-admission-queue/queue.blood "$scratch/queue/"
# Shared copies of codec, Merkle and header parser are byte-identical. Keep
# one canonical name and rewrite only the isolated test manifests.
P="$here/../peer-block-body-transport"
for f in tx blake2 blake3; do cmp "$here/../core-workspace/txcodec/$f.blood" "$P/deps/transaction-codec/$f.blood"; done
for f in tree branch; do cmp "$here/../core-workspace/merkle/$f.blood" "$P/deps/merkle/$f.blood"; done
for f in header hash parse; do cmp "$here/../core-workspace/header/$f.blood" "$P/deps/peer-header/deps/header-parser/$f.blood"; done
sed -E 's/, source: \.Path \{ path: "[^"]+" \}//g; s/blood_kaspa_tx_hash_lab/kaspa_txcodec/g' "$P/body/package.blood" > "$scratch/wire-body/package.blood"
cp "$P/body/wire.blood" "$scratch/wire-body/"
sed -E 's/, source: \.Path \{ path: "[^"]+" \}//g' "$P/deps/peer-header/transport/package.blood" > "$scratch/wire-header/package.blood"
cp "$P/deps/peer-header/transport/wire.blood" "$scratch/wire-header/"
sed 's/blood_kaspa_tx_hash_lab/kaspa_txcodec/g' "$here"/../accepted-tx-state/package.blood > "$scratch/accepted/package.blood"
cp "$here"/../accepted-tx-state/accepted.blood "$scratch/accepted/"
cp "$here"/../utxo-state/{package,state}.blood "$scratch/utxo/"
cp "$here"/../storage-mass/{package,mass}.blood "$scratch/mass/"
cp "$here"/../script-crypto/{package,hash_ops,sighash}.blood "$scratch/digest/"
cp "$here"/../signature-verification/{package,verify}.blood "$scratch/signature/"
cp "$here"/../script-signature-context/{package,context}.blood "$scratch/sigcontext/"
cp "$here"/../transaction-context-validation/{package,contextual}.blood "$scratch/txcontext/"
sed '/test_deps:/,$d' "$here"/../consensus-replay-orchestrator/package.blood > "$scratch/orchestrator/package.blood"
printf '}
' >> "$scratch/orchestrator/package.blood"
cp "$here"/../consensus-replay-orchestrator/orchestrator.blood "$scratch/orchestrator/"
cp "$here"/../utxo-commitment/{package,commitment}.blood "$scratch/commitment/"
cp "$here"/../consensus-replay-driver/{package,driver}.blood "$scratch/driver/"
sed '/test_deps:/,$d' "$here"/../consensus-chain-replay/package.blood > "$scratch/chain/package.blood"
printf '}\n' >> "$scratch/chain/package.blood"
cp "$here"/../consensus-chain-replay/chain.blood "$scratch/chain/"
cp "$here"/../storage-codec/{package,key}.blood "$scratch/storage-codec/"
cp "$here"/../storage-value/{package,value}.blood "$scratch/storage-value/"
cp "$here"/../utxo-persistence/{package,codec,fs}.blood "$scratch/utxo-persistence/"
cp "$here"/../storage-revision-replay/{package,replay}.blood "$scratch/storage-revision-replay/"
cp "$here"/../storage-journal/{package,journal,disk}.blood "$scratch/storage-journal/"
cp "$here"/../journal-state-replay/{package,adapter}.blood "$scratch/journal-state-replay/"
sed '/test_deps:/,$d' "$here"/../consensus-replay-persistence/package.blood > "$scratch/persistence/package.blood"
printf '}\n' >> "$scratch/persistence/package.blood"
cp "$here"/../consensus-replay-persistence/persistence.blood "$scratch/persistence/"
cp "$here"/../node-state-replay-service/{package,service}.blood "$scratch/service/"
sed '/test_deps:/,$d' "$here"/../node-state-plan-validation/package.blood > "$scratch/plan/package.blood"
printf '}\n' >> "$scratch/plan/package.blood"
cp "$here"/../node-state-plan-validation/plan.blood "$scratch/plan/"
cp "$here"/*.blood "$scratch/coordinator/"
printf 'Workspace { members: ["header","pow","isolation","context","reachability","order","ghostdag","work","daa","pipeline","body","txcodec","merkle","transaction-validation","block-body-validation","admission","queue","wire-body","wire-header","accepted","utxo","mass","digest","signature","sigcontext","txcontext","orchestrator","commitment","driver","chain","persistence","storage-codec","storage-value","utxo-persistence","storage-revision-replay","storage-journal","journal-state-replay","service","plan","coordinator"], toolchain:"0.0.22" }\n' > "$scratch/workspace.blood"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
(cd "$scratch"; blood check; blood test --engine vm -k "vm "; blood test --engine native --dev --timeout 120; blood test --engine native --release --timeout 120; blood lint)

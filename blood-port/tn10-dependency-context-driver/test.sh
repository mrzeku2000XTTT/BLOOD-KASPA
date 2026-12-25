#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-dependency-context.XXXXXX")"
echo "TN10 dependency-context source-only workspace: $scratch"
if [[ "${KEEP_WORKSPACE:-0}" != 1 ]]; then trap 'rm -rf -- "$scratch"' EXIT; fi
mkdir -p "$scratch/"{header,pow,isolation,context,reachability,order,ghostdag,work,daa,pipeline,body,txcodec,merkle,transaction-validation,block-body-validation,admission,queue,wire-body,wire-header,utxo,commitment,coinbase,bootstrap,seq,bundle,pruning,window,checkpoint,frontier,sync,grpc,envelope,node,relay,txevidence,digest,verification,mass,sigcontext,txcontext,historical,key,value,persist,journal,archive-disk,catalog,coordinator,numeric,acquisition,progress}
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
printf '}\n' >> "$scratch/queue/package.blood"
cp "$here"/../block-admission-queue/queue.blood "$scratch/queue/"
P="$here/../peer-block-body-transport"
for f in tx blake2 blake3; do cmp "$here/../core-workspace/txcodec/$f.blood" "$P/deps/transaction-codec/$f.blood"; done
for f in tree branch; do cmp "$here/../core-workspace/merkle/$f.blood" "$P/deps/merkle/$f.blood"; done
for f in header hash parse; do cmp "$here/../core-workspace/header/$f.blood" "$P/deps/peer-header/deps/header-parser/$f.blood"; done
sed -E 's/, source: \.Path \{ path: "[^"]+" \}//g; s/blood_kaspa_tx_hash_lab/kaspa_txcodec/g' "$P/body/package.blood" > "$scratch/wire-body/package.blood"
cp "$P/body/wire.blood" "$scratch/wire-body/"
sed -E 's/, source: \.Path \{ path: "[^"]+" \}//g' "$P/deps/peer-header/transport/package.blood" > "$scratch/wire-header/package.blood"
cp "$P/deps/peer-header/transport/wire.blood" "$scratch/wire-header/"
cp "$here"/../utxo-state/{package,state}.blood "$scratch/utxo/"
cp "$here"/../utxo-commitment/{package,commitment}.blood "$scratch/commitment/"
cp "$here"/../coinbase-reward/{package,coinbase,genesis,params,subsidies}.blood "$scratch/coinbase/"
cp "$here"/../genesis-bootstrap/bootstrap.blood "$scratch/bootstrap/"
sed 's/blood_kaspa_tx_hash_lab/kaspa_txcodec/g' "$here/../genesis-bootstrap/package.blood" > "$scratch/bootstrap/package.blood"
sed '/toolchain:/d' "$here"/../sequence-commit/package.blood > "$scratch/seq/package.blood"
cp "$here"/../sequence-commit/{primitive,short_hash,tags}.blood "$scratch/seq/"
# The actual prior source copies are byte identical; stage one
# canonical namespace and retain the bundle's additional isolation helper.
B="$here/../tn10-header-bundle-context"
for f in header hash parse; do cmp "$B/$f.blood" "$here/../core-workspace/header/$f.blood"; done
for f in pow target; do cmp "$B/$f.blood" "$here/../core-workspace/pow/$f.blood"; done
for f in check daa candidate; do cmp "$B/$f.blood" "$here/../daa-consensus-check/$f.blood"; done
cmp "$B/isolation.blood" "$here/../block-validation/isolation.blood"
cmp "$B/work.blood" "$here/../block-work/work.blood"
cp "$B/tn10_isolation.blood" "$scratch/isolation/"
cp "$B/bundle.blood" "$scratch/bundle/"
printf 'Package {name:"kaspa_tn10_header_bundle_context",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_pow"},Dep{name:"kaspa_block_work"},Dep{name:"kaspa_block_validation"},Dep{name:"kaspa_tn10_daa_consensus_check"}]}\n' > "$scratch/bundle/package.blood"
A="$here/../pruning-proof-authentication"
for f in pow target check daa candidate work header; do cmp "$A/$f.blood" "$B/$f.blood"; done
cmp "$A/coloring.blood" "$here/../core-workspace/ghostdag/coloring.blood"
cp "$A"/{auth,compare,derive,structure}.blood "$scratch/pruning/"
printf 'Package {name:"kaspa_pruning_proof_authentication",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_pow"},Dep{name:"kaspa_block_work"},Dep{name:"kaspa_tn10_daa_consensus_check"},Dep{name:"kaspa_ghostdag"}]}\n' > "$scratch/pruning/package.blood"
cp "$here"/../tn10-window-history-bootstrap/{package,history}.blood "$scratch/window/"
cp "$here"/../tn10-window-checkpoint/{package,checkpoint}.blood "$scratch/checkpoint/"
cp "$here"/../tn10-frontier-scheduler/{package,scheduler}.blood "$scratch/frontier/"
cp "$here"/../peer-sync-messages/*.blood "$scratch/sync/"
rm -f "$scratch/sync/"*_tests.blood "$scratch/sync/tests.blood" "$scratch/sync/protoc_vectors.blood"
cp "$here"/../peer-message-stream/deps/grpc-record/*.blood "$scratch/grpc/"
rm -f "$scratch/grpc/"*_tests.blood "$scratch/grpc/tests.blood"
cp "$here"/../peer-message-stream/stream/envelope.blood "$scratch/envelope/"
printf 'Package {name:"kaspa_peer_message_stream",src:".",caps:[],deps:[Dep{name:"kaspa_grpc_record"}]}\n' > "$scratch/envelope/package.blood"
cp "$here"/../tn10-node-pipeline/{package,pipeline}.blood "$scratch/node/"
cp "$here"/../tn10-frontier-relay-intake/{package,intake}.blood "$scratch/relay/"
cp "$here"/../tn10-transaction-evidence/{package,evidence}.blood "$scratch/txevidence/"
cp "$here"/../script-crypto/{package,hash_ops,sighash}.blood "$scratch/digest/"
cp "$here"/../signature-verification/{package,verify}.blood "$scratch/verification/"
cp "$here"/../storage-mass/{package,mass}.blood "$scratch/mass/"
cp "$here"/../script-signature-context/{package,context}.blood "$scratch/sigcontext/"
cp "$here"/../transaction-context-validation/{package,contextual}.blood "$scratch/txcontext/"
cp "$here"/../historical-indexed-state-replay/{package,index,replay,archive_roster}.blood "$scratch/historical/"
cp "$here"/../storage-codec/{package,key}.blood "$scratch/key/"
cp "$here"/../storage-value/{package,value}.blood "$scratch/value/"
cp "$here"/../utxo-persistence/{package,codec,fs}.blood "$scratch/persist/"
cp "$here"/../storage-journal/{package,journal,disk}.blood "$scratch/journal/"
cp "$here"/../archive-indexed-persistent-state/{package,index,disk}.blood "$scratch/archive-disk/"
cp "$here"/../node-candidate-storage/{package,catalog,disk,evidence}.blood "$scratch/catalog/"

cp "$here"/../tn10-node-evidence-coordinator/{package,coordinator}.blood "$scratch/coordinator/"
cp "$here"/../tn10-numeric-window-service/{package,handoff,window}.blood "$scratch/numeric/"
cp "$here"/../tn10-window-acquisition/{package,acquisition}.blood "$scratch/acquisition/"
cp "$here"/../tn10-sync-progress-store/{package,progress,disk}.blood "$scratch/progress/"
# Add unchanged source of the nonlinear authority and exact shared dependencies.
mkdir -p "$scratch/"{ghost-bounded,coinbase-context,archive-context,archive-header,profile,full-window,nonlinear,driver}
N="$here/../tn10-nonlinear-header-authority"
cp "$N/authority.blood" "$scratch/nonlinear/"
sed 's/kaspa_public_pow_validation/kaspa_pow/g' "$N/package.blood" > "$scratch/nonlinear/package.blood"
cp "$here"/../full-window-history-authority/{package,authority,known}.blood "$scratch/full-window/"
cp "$here"/../ghostdag-bounded-archive/{package,coloring}.blood "$scratch/ghost-bounded/"
C="$here/../coinbase-context-validation"
for f in coinbase genesis params subsidies; do cmp "$C/$f.blood" "$scratch/coinbase/$f.blood";done
cp "$C/context.blood" "$scratch/coinbase-context/"
printf 'Package{name:"kaspa_coinbase_context_validation",src:".",caps:[],deps:[Dep{name:"kaspa_coinbase_reward"}]}\n' > "$scratch/coinbase-context/package.blood"
R="$here/../archive-context-windows"
cp "$R"/{archive,archive_ids,windows}.blood "$scratch/archive-context/"
sed -e 's/kaspa_public_pow_validation/kaspa_pow/g' -e 's/blood_kaspa_tx_hash_lab/kaspa_txcodec/g' "$R/package.blood" > "$scratch/archive-context/package.blood"
# All standalone copies are checked byte identical before sharing.
H="$here/../archive-header-context"
for f in header hash parse; do cmp "$H/$f.blood" "$scratch/header/$f.blood";done
for f in pow target; do cmp "$H/$f.blood" "$scratch/pow/$f.blood";done
cmp "$H/isolation.blood" "$scratch/isolation/isolation.blood"
cmp "$H/work.blood" "$scratch/work/work.blood"
cmp "$H/windows.blood" "$scratch/archive-context/windows.blood"
cmp "$H/coloring.blood" "$scratch/ghost-bounded/coloring.blood"
cp "$H"/{adapter,archive_isolation,authority}.blood "$scratch/archive-header/"
# archive_isolation calls prior internal isolation helpers, which are bare
# functions in exact source; shared package resolution checked below.
printf 'Package{name:"kaspa_archive_header_context",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_pow"},Dep{name:"kaspa_block_work"},Dep{name:"kaspa_block_validation"},Dep{name:"kaspa_archive_context_windows"},Dep{name:"kaspa_ghostdag_bounded_archive"}]}\n' > "$scratch/archive-header/package.blood"
P="$here/../consensus-profile-context"
for f in params genesis;do cmp "$here/../consensus-params-activation/$f.blood" "$scratch/coinbase/$f.blood";done
cp "$P"/{archive_binding,known_pins,parent_levels,policy}.blood "$scratch/profile/"
sed 's/kaspa_consensus_params_activation/kaspa_coinbase_reward/g' "$P/package.blood" > "$scratch/profile/package.blood"
if [[ "${1:-vm}" == native ]];then python3 "$here/materialize.py";fi
cp "$here"/*.blood "$scratch/driver/"
# Native-scale fixture intentionally excluded on VM and privacy lanes.
if [[ "${1:-vm}" != native ]];then rm -f "$scratch/driver/native_full_tests.blood" "$scratch/driver/native_fixture_tests.blood";fi
printf 'Workspace { members: ["header","pow","isolation","context","reachability","order","ghostdag","work","daa","pipeline","body","txcodec","merkle","transaction-validation","block-body-validation","admission","queue","wire-body","wire-header","utxo","commitment","coinbase","bootstrap","seq","bundle","pruning","window","checkpoint","frontier","sync","grpc","envelope","node","relay","txevidence","digest","verification","mass","sigcontext","txcontext","historical","key","value","persist","journal","archive-disk","catalog","coordinator","numeric","acquisition","progress","ghost-bounded","coinbase-context","archive-context","archive-header","profile","full-window","nonlinear","driver"],toolchain:"0.0.22" }\n' > "$scratch/workspace.blood"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
mkdir -p "$scratch/tmp";export TMPDIR="$scratch/tmp" BLOOD_PKG_CACHE="$scratch/pkg-cache"
cd "$scratch"
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint driver
case "${1:-vm}" in
check) ;;
vm) "${BLOOD:-blood}" test driver --engine vm --timeout 180;;
native) "${BLOOD:-blood}" test driver --engine native --release --timeout 600;;
privacy)
mkdir probe
printf 'Package{name:"kaspa_dependency_context_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_tn10_dependency_context_driver",caps:[.Fs]}]}\n' > probe/package.blood
sed -i 's/"driver"\]/"driver","probe"]/' workspace.blood
cat > probe/probe.blood <<'BLOOD2'
namespace unrelated.probe
pub fn fake_root(mut r:kaspa.dependency_context.Root) {r.clock=0}
pub fn fake_session(mut s:kaspa.dependency_context.Session,v:kaspa.dependency_context.View){s.view=v.clone()}
pub fn fake_plan(r:kaspa.dependency_context.Report)->kaspa.dependency_context.Plan{
    kaspa.dependency_context.Plan{r:r.clone(),root_authority:.None,target_context:.None}
}
BLOOD2
if "${BLOOD:-blood}" check > privacy.log 2>&1;then echo "FORGERY UNEXPECTEDLY PASSED";exit 1;fi
cat privacy.log
grep -F 'sealed_field_write: clock' privacy.log
grep -F 'sealed_field_write: view' privacy.log
grep -F 'privacy_violation: priv struct literal' privacy.log
cat > probe/probe.blood <<'BLOOD3'
namespace unrelated.probe
pub fn expose_internal(p:kaspa.dependency_context.Plan)->kaspa.dependency_context.Action{
    kaspa.dependency_context.next_action(p,[],0)
}
BLOOD3
if "${BLOOD:-blood}" check > private-helper.log 2>&1;then echo "PRIVATE HELPER EXPOSED";exit 1;fi
grep -F 'unbound_name: kaspa.dependency_context.next_action' private-helper.log
cat > probe/probe.blood <<'BLOOD4'
namespace kaspa.dependency_context
pub fn impersonate(r:Report)->Plan{Plan{r:r.clone(),root_authority:.None,target_context:.None}}
BLOOD4
if "${BLOOD:-blood}" check > same-namespace.log 2>&1;then echo "SAME NAMESPACE FORGERY";exit 1;fi
grep -F 'privacy_violation: priv struct literal' same-namespace.log
;;
*) exit 2;;
esac

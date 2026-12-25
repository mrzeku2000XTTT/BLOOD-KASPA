#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-node-candidates.XXXXXX")"
echo "Candidate storage source-only test workspace: $scratch"
trap 'rm -rf -- "$scratch"' EXIT
mkdir -p "$scratch/"{header,pow,isolation,context,reachability,order,ghostdag,work,daa,pipeline,body,txcodec,merkle,transaction-validation,block-body-validation,admission,queue,wire-body,wire-header,utxo,commitment,coinbase,bootstrap,seq,bundle,pruning,window,checkpoint,frontier,sync,grpc,envelope,node,relay,txcontext,mass,digest,verification,sigcontext,indexed,key,value,persist,journal,indexed-disk,candidates}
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
cp "$here"/../transaction-context-validation/{package,contextual}.blood "$scratch/txcontext/"
cp "$here"/../storage-mass/{package,mass}.blood "$scratch/mass/"
cp "$here"/../script-crypto/{package,hash_ops,sighash}.blood "$scratch/digest/"
cp "$here"/../signature-verification/{package,verify}.blood "$scratch/verification/"
cp "$here"/../script-signature-context/{package,context}.blood "$scratch/sigcontext/"
cp "$here"/../historical-indexed-state-replay/{package,index,replay,archive_roster}.blood "$scratch/indexed/"
cp "$here"/../archive-indexed-persistent-state/{package,index,disk}.blood "$scratch/indexed-disk/"
for triplet in "storage-codec:key:key" "storage-value:value:value" "utxo-persistence:persist:codec,fs" "storage-journal:journal:journal,disk"; do
  IFS=: read -r src dst files <<< "$triplet"
  cp "$here/../$src/package.blood" "$scratch/$dst/"
  IFS=, read -ra parts <<< "$files"
  for f in "${parts[@]}"; do cp "$here/../$src/$f.blood" "$scratch/$dst/"; cmp "$here/../$src/$f.blood" "$scratch/$dst/$f.blood"; done
done
cp "$here"/*.blood "$scratch/candidates/"
python3 "$here/../historical-indexed-state-replay/materialize.py"
python3 - "$here/.." "$scratch/candidates" <<'PY2'
from pathlib import Path
import sys,re,json
b=Path(sys.argv[1]);out=Path(sys.argv[2])
text=(b/'tn10-node-pipeline/fixtures_tests.blood').read_text()
t=text[:text.index('fn check0(')]
t=t.replace('namespace kaspa.tn10_node_pipeline','namespace kaspa.node_candidates')
t+='\n'+next(l for l in text.splitlines()if l.startswith('fn actual_bodies('))+'\n'
r=(b/'tn10-frontier-relay-intake/oracle_tests.blood').read_text()
for name in ('in_row','child8','good7','wrong_route7'):
 t+='\n'+next(l for l in r.splitlines()if l.startswith('fn '+name+'('))
pin=json.loads((b/'tn10-frontier-relay-intake/source-receipt.json').read_text())['source_pins']['8']
t+='\nfn relay_pin8()->Vec<u8>{['+','.join(map(str,bytes.fromhex(pin)))+']}\n'
(out/'current_fixture.blood').write_text(t)
p=b/'historical-indexed-state-replay';basic=(p/'basic_tests.blood').read_text()
helpers=basic[basic.index('fn hex_bytes'):basic.index('test "packed')]
full=(p/'native-full-tests.blood.native').read_text()
line=next(l for l in full.splitlines()if l.startswith('fn archived_4994('))
seed=full[full.index('fn seed_4994('):full.index('fn verify_child_691(')]
t='namespace kaspa.node_candidates\n'+helpers+'\n'+line+'\n'+seed
(out/'archive_fixture.blood').write_text(t.replace('ArchiveBlock','kaspa.historical_indexed.ArchiveBlock'))
PY2
printf 'Workspace { members: ["header","pow","isolation","context","reachability","order","ghostdag","work","daa","pipeline","body","txcodec","merkle","transaction-validation","block-body-validation","admission","queue","wire-body","wire-header","utxo","commitment","coinbase","bootstrap","seq","bundle","pruning","window","checkpoint","frontier","sync","grpc","envelope","node","relay","txcontext","mass","digest","verification","sigcontext","indexed","key","value","persist","journal","indexed-disk","candidates"], toolchain:"0.0.22" }\n' > "$scratch/workspace.blood"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
mkdir -p "$scratch/tmp";export TMPDIR="$scratch/tmp" BLOOD_PKG_CACHE="$scratch/pkg-cache"
cd "$scratch"
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint candidates
case "${1:-vm}" in
vm) "${BLOOD:-blood}" test candidates --engine vm -k "vm " --timeout 180;;
native) "${BLOOD:-blood}" test candidates --engine native --release --timeout 600 --show-output;;
crash)
    cp "$here/crash-driver.blood.entry" "$scratch/candidates/main.blood"
    sed -i '1s/caps:\[.Fs\]/entry:"kaspa.node_candidates.main",caps:[.Fs,.Env,.Stdio]/' "$scratch/candidates/package.blood"
    "${BLOOD:-blood}" check
    "${BLOOD:-blood}" build kaspa.node_candidates.main --release -o "$scratch/crash-driver"
    python3 "$here/crash.py" "$scratch/crash-driver" "$scratch/crash-files" "$here/oracle.json"
    ;;
check) ;;
*) exit 2;;
esac

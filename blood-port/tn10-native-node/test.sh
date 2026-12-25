#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-tn10-native-node.XXXXXX")"
echo "TN10 unified native node source-only workspace: $scratch"
if [[ "${KEEP_WORKSPACE:-0}" != 1 ]]; then trap 'rm -rf -- "$scratch"' EXIT; fi
mkdir -p "$scratch/"{header,pow,isolation,context,reachability,order,ghostdag,work,daa,pipeline,body,txcodec,merkle,transaction-validation,block-body-validation,admission,queue,wire-body,wire-header,utxo,commitment,coinbase,bootstrap,seq,bundle,pruning,window,checkpoint,frontier,sync,grpc,envelope,node,relay,txevidence,digest,verification,mass,sigcontext,txcontext,historical,key,value,persist,journal,archive-disk,catalog,coordinator,numeric,acquisition,progress,ibd,local-checkpoint,authority,startup,keepalive,genesis-protocol,availability,query,native-node}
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
cp "$here"/../peer-ibd-session/session/session.blood "$scratch/ibd/"
printf 'Package {name:"kaspa_peer_ibd_session",src:".",caps:[],deps:[Dep{name:"kaspa_peer_block_body_transport"},Dep{name:"kaspa_peer_header_transport"}]}\n' > "$scratch/ibd/package.blood"
cp "$here"/../peer-sync-checkpoint/session/{package,session,disk}.blood "$scratch/local-checkpoint/"
cp "$here"/../tn10-local-predecessor-authority/authority.blood "$scratch/authority/"
sed 's/caps:\[\]/caps:[.Fs]/; s/Dep{name:"kaspa_peer_sync_checkpoint"}/Dep{name:"kaspa_peer_sync_checkpoint",caps:[.Fs]}/' "$here/../tn10-local-predecessor-authority/package.blood" > "$scratch/authority/package.blood"
cp "$here"/../tn10-node-startup/{package,startup}.blood "$scratch/startup/"
cp "$here"/../p2p-codec/{package,keepalive}.blood "$scratch/keepalive/"
cp "$here"/../node-p2p-genesis-server/app/protocol.blood "$scratch/genesis-protocol/"
printf 'Package {name:"kaspa_p2p_genesis_protocol",src:".",caps:[],deps:[Dep{name:"kaspa_genesis_bootstrap"},Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_peer_block_body_transport"},Dep{name:"kaspa_peer_message_stream"},Dep{name:"kaspa_peer_sync_messages"},Dep{name:"kaspa_p2p_keepalive"}]}\n' > "$scratch/genesis-protocol/package.blood"
cp "$here"/../utxo-availability-evidence/{package,availability}.blood "$scratch/availability/"
# Stage existing query as a read-only library (no second executable entry).
cp "$here"/../tn10-node-checkpoint-query/{query,recovery}.blood "$scratch/query/"
sed -e 's/entry:"kaspa.tn10_node_query.main",//' -e 's/caps:\[.Fs,.Env,.Stdio\]/caps:[.Fs]/' "$here"/../tn10-node-checkpoint-query/package.blood > "$scratch/query/package.blood"
python3 "$here/../tn10-transaction-evidence/materialize.py"
python3 "$here"/../tn10-node-checkpoint-query/generate.py --check --emit "$scratch/query"
cp "$here"/*.blood "$scratch/native-node/"
python3 "$here/generate.py" --check --emit "$scratch/native-node"
printf 'Workspace {members:["header","pow","isolation","context","reachability","order","ghostdag","work","daa","pipeline","body","txcodec","merkle","transaction-validation","block-body-validation","admission","queue","wire-body","wire-header","utxo","commitment","coinbase","bootstrap","seq","bundle","pruning","window","checkpoint","frontier","sync","grpc","envelope","node","relay","txevidence","digest","verification","mass","sigcontext","txcontext","historical","key","value","persist","journal","archive-disk","catalog","coordinator","numeric","acquisition","progress","ibd","local-checkpoint","authority","startup","keepalive","genesis-protocol","availability","query","native-node"],toolchain:"0.0.22"}\n' > "$scratch/workspace.blood"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
mkdir -p "$scratch/tmp";export TMPDIR="$scratch/tmp" BLOOD_PKG_CACHE="$scratch/pkg-cache"
cd "$scratch"
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint native-node
if [[ "${CHECK_ONLY:-0}" == 1 ]]; then exit 0; fi
"${BLOOD:-blood}" test native-node --engine vm -k "vm " --timeout 180
"${BLOOD:-blood}" test native-node --engine native --release --timeout 600
"${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$scratch/blood-tn10-node"
# Compiler-negative boundary test, separate external package, never run.
mkdir -p "$scratch/probe"
cp "$here/privacy-probe.blood.external-negative" "$scratch/probe/probe.blood"
printf 'Package {name:"kaspa_native_node_privacy_probe",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_tn10_native_node",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_tn10_node_startup",caps:[.Fs]},Dep{name:"kaspa_tn10_node_checkpoint_query",caps:[.Fs]}]}\n' > "$scratch/probe/package.blood"
sed -i 's/"native-node"\]/"native-node","probe"]/' "$scratch/workspace.blood"
if "${BLOOD:-blood}" check > "$scratch/privacy.log" 2>&1; then echo "FAIL: private CLI helpers exported";exit 1;fi
for f in config sources status_json;do grep -F "unbound_name: kaspa.tn10_native_node.$f" "$scratch/privacy.log";done
cp "$here/privacy-forge.blood.external-negative" "$scratch/probe/probe.blood"
if "${BLOOD:-blood}" check > "$scratch/privacy-forge.log" 2>&1; then echo "FAIL: external opaque Snapshot construction compiled";exit 1;fi
grep -Ei 'privacy_violation|priv struct literal|private|not exported|inaccessible' "$scratch/privacy-forge.log"
sed -i 's/,"probe"//' "$scratch/workspace.blood"
# Reuse actual verified progress-store crash driver for scratch-only
# candidate-ahead interruption, never link it to production node binary.
cp "$here"/../tn10-sync-progress-store/{oracle.blood,crash-driver.blood.entry} "$scratch/progress/"
mv "$scratch/progress/crash-driver.blood.entry" "$scratch/progress/main.blood"
python3 - "$here/.." "$scratch/progress/fixture.blood" <<'PY2'
import sys,pathlib
p=pathlib.Path(sys.argv[1]);a=p/'tn10-window-acquisition'
base=(a/'oracle_tests.blood').read_text();full=(a/'native_fixture_tests.blood').read_text()
names=['initial8_source','initial8_rows','good7','expanded78_source','expanded78_rows','expanded678_source','expanded678_rows','new_route6','expanded678_checkpoint_pin']
text='namespace kaspa.tn10_sync_progress\n'
text+='priv fn unhex(s:[u8])->Vec<u8>{let v:Vec<u8>=[];for i in 0..s.len()/2{let a=s[2*i];let b=s[2*i+1];v.push(((if a<=57{a-48}else{a-87})<<4)|(if b<=57{b-48}else{b-87}))};move v}\n'
for n in names:text+='priv '+next(l for l in (base+'\n'+full).splitlines()if l.startswith('fn '+n+'('))+'\n'
node=(p/'tn10-node-pipeline/fixtures_tests.blood').read_text()
text+='priv '+next(l for l in node.splitlines()if l.startswith('fn body8('))+'\n'
pathlib.Path(sys.argv[2]).write_text(text)
PY2
sed -i '1s/caps:\[.Fs\]/entry:"kaspa.tn10_sync_progress.main",caps:[.Fs,.Env,.Stdio]/' "$scratch/progress/package.blood"
sed -i 's/,"startup","keepalive","genesis-protocol","availability","query","native-node"//' "$scratch/workspace.blood"
"${BLOOD:-blood}" build kaspa.tn10_sync_progress.main --release -o "$scratch/test-progress-crash"
python3 "$here/smoke.py" "$scratch/blood-tn10-node" "$scratch/test-progress-crash" "$scratch" "$here/fixture-manifest.json"
sha256sum "$scratch/blood-tn10-node"
if [[ -n "${OUTPUT_BIN:-}" ]];then cp "$scratch/blood-tn10-node" "$OUTPUT_BIN";fi

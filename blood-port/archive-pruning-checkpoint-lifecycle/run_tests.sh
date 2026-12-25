#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-pruning-lifecycle.XXXXXX")"
echo "Pruning checkpoint lifecycle source-only test workspace: $scratch"
mkdir -p "$scratch/"{header,body,txcodec,merkle,blockbody,isolation,context,mass,digest,verification,sigcontext,utxo,commitment,wirebody,wireheader,coinbase,bootstrap,work,seq,pow,ghostdag,archive,history,boundary,windows,extended,replay,sequence,later,integrated,bridge,prune,review,proof,headeriso,bundle,fullwindow,keycodec,valuecodec,startup,persist,journal,pruningimport,lifecycle}
cp "$here"/../core-workspace/header/{package,header,hash,parse}.blood "$scratch/header/"
cp "$here"/../core-workspace/body/{package,parse}.blood "$scratch/body/"
cp "$here"/../core-workspace/txcodec/{package,tx,blake2,blake3}.blood "$scratch/txcodec/"
cp "$here"/../core-workspace/merkle/{package,branch,tree}.blood "$scratch/merkle/"
cp "$here"/../block-body-validation/{package,body_isolation}.blood "$scratch/blockbody/"
cp "$here"/../transaction-validation/{package,validation}.blood "$scratch/isolation/"
cp "$here"/../transaction-context-validation/{package,contextual}.blood "$scratch/context/"
cp "$here"/../storage-mass/{package,mass}.blood "$scratch/mass/"
cp "$here"/../script-crypto/{package,hash_ops,sighash}.blood "$scratch/digest/"
cp "$here"/../signature-verification/{package,verify}.blood "$scratch/verification/"
cp "$here"/../script-signature-context/{package,context}.blood "$scratch/sigcontext/"
cp "$here"/../utxo-state/{package,state}.blood "$scratch/utxo/"
cp "$here"/../utxo-commitment/{package,commitment}.blood "$scratch/commitment/"
P="$here/../peer-block-body-transport"
for f in tx blake2 blake3; do cmp "$here/../core-workspace/txcodec/$f.blood" "$P/deps/transaction-codec/$f.blood"; done
for f in tree branch; do cmp "$here/../core-workspace/merkle/$f.blood" "$P/deps/merkle/$f.blood"; done
for f in header hash parse; do cmp "$here/../core-workspace/header/$f.blood" "$P/deps/peer-header/deps/header-parser/$f.blood"; done
sed -E 's/, source: \.Path \{ path: "[^"]+" \}//g; s/blood_kaspa_tx_hash_lab/kaspa_txcodec/g' "$P/body/package.blood" > "$scratch/wirebody/package.blood"
cp "$P/body/wire.blood" "$scratch/wirebody/"
sed -E 's/, source: \.Path \{ path: "[^"]+" \}//g' "$P/deps/peer-header/transport/package.blood" > "$scratch/wireheader/package.blood"
cp "$P/deps/peer-header/transport/wire.blood" "$scratch/wireheader/"
for f in coinbase params genesis subsidies; do cmp "$here/../coinbase-reward/$f.blood" "$here/../coinbase-context-validation/$f.blood"; done
cp "$here"/../coinbase-context-validation/{package,coinbase,context,genesis,params,subsidies}.blood "$scratch/coinbase/"
cp "$here"/../genesis-bootstrap/bootstrap.blood "$scratch/bootstrap/"
sed 's/kaspa_coinbase_reward/kaspa_coinbase_context_validation/g; s/blood_kaspa_tx_hash_lab/kaspa_txcodec/g' "$here"/../genesis-bootstrap/package.blood > "$scratch/bootstrap/package.blood"
cp "$here"/../block-work/{package,work}.blood "$scratch/work/"
sed '/toolchain:/d' "$here"/../sequence-commit/package.blood > "$scratch/seq/package.blood"
cp "$here"/../sequence-commit/{primitive,short_hash,tags}.blood "$scratch/seq/"
cmp "$here"/../pow-validation/header.blood "$here"/../core-workspace/header/header.blood
sed '/caps: \[\]/a\    deps:[Dep {name:"kaspa_header_parser"}]' "$here"/../pow-validation/package.blood > "$scratch/pow/package.blood"
cp "$here"/../pow-validation/{pow,target}.blood "$scratch/pow/"
cp "$here"/../ghostdag-bounded-archive/{package,coloring}.blood "$scratch/ghostdag/"
sed 's/blood_kaspa_tx_hash_lab/kaspa_txcodec/g' "$here"/../genesis-coinbase-archive-extended/package.blood > "$scratch/archive/package.blood"
cp "$here"/../genesis-coinbase-archive-extended/{archive_ids,replay}.blood "$scratch/archive/"
cp "$here"/../historical-transaction-acceptance/{package,archive_roster,history}.blood "$scratch/history/"
cp "$here"/../archive-ordinary-boundary/{package,orchestrator}.blood "$scratch/boundary/"
sed 's/blood_kaspa_tx_hash_lab/kaspa_txcodec/g' "$here/../archive-context-windows/package.blood" > "$scratch/windows/package.blood"
cp "$here"/../archive-context-windows/{archive,archive_ids,windows}.blood "$scratch/windows/"
cp "$here"/../historical-transaction-replay-extended/{package,archive_roster,extended}.blood "$scratch/extended/"
cp "$here"/../archive-ordinary-replay-extended/{package,replay}.blood "$scratch/replay/"
cp "$here"/../active-sequence-state/{package,state}.blood "$scratch/sequence/"
cp "$here"/../historical-transaction-replay-later/{package,archive_roster,later}.blood "$scratch/later/"
cp "$here"/../archive-ordinary-replay-later/{package,replay}.blood "$scratch/integrated/"
cp "$here"/../archive-history-bridge/{package,bridge}.blood "$scratch/bridge/"
P="$here/../archive-pruning-finality-authority"
for f in header hash parse; do cmp "$P/$f.blood" "$here/../core-workspace/header/$f.blood"; done
cmp "$P/work.blood" "$here/../block-work/work.blood"
cp "$P"/{authority,source}.blood "$scratch/prune/"
printf 'Package {name:"kaspa_archive_pruning_finality_authority",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_block_work"}]}\n' > "$scratch/prune/package.blood"
cp "$here"/../archive-pruning-body-authority/{package,authority}.blood "$scratch/review/"
A="$here/../pruning-proof-authentication"
for f in header pow target work; do
 case "$f" in header) ref="$here/../core-workspace/header/header.blood";; pow|target) ref="$here/../pow-validation/$f.blood";; work) ref="$here/../block-work/work.blood";; esac
 cmp "$A/$f.blood" "$ref"
done
cp "$A"/{auth,compare,derive,structure,coloring,candidate,daa,check}.blood "$scratch/proof/"
printf 'Package {name:"kaspa_pruning_proof_authentication",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_public_pow_validation"},Dep{name:"kaspa_block_work"}]}\n' > "$scratch/proof/package.blood"
B="$here/../tn10-header-bundle-context"
for f in candidate daa check; do cmp "$B/$f.blood" "$A/$f.blood"; done
cp "$B"/{isolation,tn10_isolation}.blood "$scratch/headeriso/"
printf 'Package {name:"kaspa_block_validation",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_public_pow_validation"}]}\n' > "$scratch/headeriso/package.blood"
cp "$B/bundle.blood" "$scratch/bundle/"
printf 'Package {name:"kaspa_tn10_header_bundle_context",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_public_pow_validation"},Dep{name:"kaspa_block_work"},Dep{name:"kaspa_block_validation"},Dep{name:"kaspa_pruning_proof_authentication"}]}\n' > "$scratch/bundle/package.blood"
cp "$here"/../full-window-history-authority/{package,authority,known}.blood "$scratch/fullwindow/"
cp "$here"/../storage-codec/{package,key}.blood "$scratch/keycodec/"
cp "$here"/../storage-value/{package,value}.blood "$scratch/valuecodec/"
cp "$here"/../archive-pruning-startup-plan/{package,startup}.blood "$scratch/startup/"
cp "$here"/../utxo-persistence/{package,codec,fs}.blood "$scratch/persist/"
cp "$here"/../storage-journal/{package,journal,disk}.blood "$scratch/journal/"
cp "$here"/../pruning-utxo-import/{package,chunk,importer}.blood "$scratch/pruningimport/"
cp "$here"/{package,lifecycle,oracle_tests}.blood "$scratch/lifecycle/"
if [[ "${ENGINE:-vm}" == native ]]; then
 python "$P/materialize.py"
 cp "$here/native_tests.blood" "$scratch/lifecycle/"
fi
python "$here/../archive-pruning-body-authority/stage_fixtures.py" "$scratch" "${ENGINE:-vm}"
if [[ "${ENGINE:-vm}" == native ]]; then
 sed 's/namespace kaspa.archive_pruning_body/namespace kaspa.archive_pruning_lifecycle/' "$scratch/review/fixture_support_tests.blood" > "$scratch/lifecycle/fixture_support_tests.blood"
 rm "$scratch/review/fixture_support_tests.blood"
fi
printf 'Workspace { members:["header","body","txcodec","merkle","blockbody","isolation","context","mass","digest","verification","sigcontext","utxo","commitment","wirebody","wireheader","coinbase","bootstrap","work","seq","pow","ghostdag","archive","history","boundary","windows","extended","replay","sequence","later","integrated","bridge","prune","review","proof","headeriso","bundle","fullwindow","keycodec","valuecodec","startup","persist","journal","pruningimport","lifecycle"],toolchain:"0.0.22" }\n' > "$scratch/workspace.blood"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
cleanup(){ rm -rf "$scratch"; }; trap cleanup EXIT
if [[ "${ENGINE:-vm}" == privacy ]]; then python "$here/privacy_tests.py" "$scratch"; exit 0; fi
(cd "$scratch"; blood check lifecycle; blood lint lifecycle; blood test lifecycle --engine "${ENGINE:-vm}" --timeout 600)

#!/usr/bin/env bash
set -euo pipefail
ENGINE="${ENGINE:-vm}"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-full-type-state.XXXXXX")"
echo "Full original archive type-state source-only test workspace: $scratch"
mkdir -p "$scratch/"{header,body,txcodec,merkle,blockbody,isolation,context,mass,digest,verification,sigcontext,utxo,commitment,wirebody,wireheader,coinbase,bootstrap,work,seq,pow,ghostdag,archive,history,boundary,windows,extended,replay,sequence,later,integrated,bridge,prune,continuous,evidence,joint}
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
cp "$here"/../active-sequence-state/package.blood "$scratch/sequence/"
cp "$here"/../historical-transaction-replay-later/{package,archive_roster,later}.blood "$scratch/later/"
cp "$here"/../archive-ordinary-replay-later/{package,replay}.blood "$scratch/integrated/"
cp "$here"/../archive-history-bridge/{package,bridge}.blood "$scratch/bridge/"
P="$here/../archive-pruning-finality-authority"
for f in header hash parse; do cmp "$P/$f.blood" "$here/../core-workspace/header/$f.blood"; done
cmp "$P/work.blood" "$here/../block-work/work.blood"
cp "$P"/{authority,source}.blood "$scratch/prune/"
printf 'Package {name:"kaspa_archive_pruning_finality_authority",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_block_work"}]}\n' > "$scratch/prune/package.blood"
full="$here/../archive-continuous-pruning-full"
python "$full/engine.py" "$scratch/continuous" "$scratch/sequence"
python "$full/materialize.py"
python "$full/compact_roster.py" "$scratch/continuous/archive_roster.blood"
cp "$full/archive_ids.blood" "$scratch/continuous/"
cp "$here"/{package,evidence,disk,expected,oracle_tests}.blood "$scratch/evidence/"
if [[ "$ENGINE" == native || "$ENGINE" == check ]]; then
 cp "$here/joint-package.blood.entry" "$scratch/joint/package.blood"
 cp "$here/native_tests.blood" "$scratch/joint/"
fi
python "$here/stage_fixtures.py" "$scratch" "${ENGINE:-vm}"
printf 'Workspace { members:["header","body","txcodec","merkle","blockbody","isolation","context","mass","digest","verification","sigcontext","utxo","commitment","wirebody","wireheader","coinbase","bootstrap","work","seq","pow","ghostdag","archive","history","boundary","windows","extended","replay","sequence","later","integrated","bridge","prune","continuous","evidence"],toolchain:"0.0.22" }\n' > "$scratch/workspace.blood"
if [[ "$ENGINE" == native || "$ENGINE" == check || "$ENGINE" == privacy ]]; then
 python "$here/../archive-full-durable-storage/stage.py" "$scratch"
 if [[ "$ENGINE" != privacy ]];then sed -i 's/],toolchain:/,"joint"],toolchain:/' "$scratch/workspace.blood";fi
fi
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
cleanup(){ rm -rf "$scratch"; }; trap cleanup EXIT
if [[ "${ENGINE:-vm}" == privacy ]]; then python "$here/privacy_tests.py" "$scratch"; exit 0; fi
if [[ "$ENGINE" == check ]];then
 (cd "$scratch"; blood check joint; blood lint joint; blood lint archive-full-disk);exit 0
fi
if [[ "$ENGINE" == native ]];then
 (cd "$scratch"; blood check joint; blood lint joint; blood lint archive-full-disk; blood test joint --engine native --timeout 1800);exit 0
fi
(cd "$scratch"; blood check evidence; blood lint evidence; blood test evidence --engine "$ENGINE" --timeout 1200)

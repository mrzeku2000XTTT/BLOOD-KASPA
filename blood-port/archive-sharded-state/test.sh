#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-archive-shard.XXXXXX")"
echo "Archive sharded state source-only test workspace: $scratch"
trap 'rm -rf "$scratch"' EXIT
mkdir -p "$scratch/"{header,body,txcodec,merkle,blockbody,isolation,context,mass,digest,verification,sigcontext,utxo,commitment,wirebody,wireheader,coinbase,bootstrap,work,seq,pow,ghostdag,archive,history,boundary,windows,extended,replay,key,value,persist,journal,sequence,later,integrated,bridge,large,shards}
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
ls "$here/../archive-ordinary-replay-later/replay.blood"
cp "$here"/../archive-ordinary-replay-later/{package,replay}.blood "$scratch/integrated/"
cp "$here"/../archive-history-bridge/{package,bridge}.blood "$scratch/bridge/"
cp "$here"/../historical-large-state-replay/{package,large,archive_roster}.blood "$scratch/large/"
for triplet in "storage-codec:key:key" "storage-value:value:value" "utxo-persistence:persist:codec,fs" "storage-journal:journal:journal,disk"; do
  IFS=: read -r src dst files <<< "$triplet"
  cp "$here/../$src/package.blood" "$scratch/$dst/"
  IFS=, read -ra parts <<< "$files"
  for f in "${parts[@]}"; do cp "$here/../$src/$f.blood" "$scratch/$dst/"; cmp "$here/../$src/$f.blood" "$scratch/$dst/$f.blood"; done
done
cp "$here"/*.blood "$scratch/shards/"
# Copy actual existing source fixture functions byte-for-byte apart from test namespace.
{
  printf 'namespace kaspa.archive_shards\n'
  grep -E '^fn source[0-9]+\(|^fn fixture\(' "$here/../archive-history-bridge/fixtures_tests.blood"
} > "$scratch/shards/actual_archive_fixture.blood"
test "$(grep -c '^fn source' "$scratch/shards/actual_archive_fixture.blood")" = 320
# Preserve actual large-state fixture and helper definitions; tests use local
# copies with qualified production types, not reconstructed transaction data.
python3 - "$here/../historical-large-state-replay" "$scratch/shards/large_fixture.blood" <<'PY2'
import sys,re,pathlib
p=pathlib.Path(sys.argv[1]);basic=(p/'basic_tests.blood').read_text()
helpers=basic[basic.index('fn hex_bytes'):basic.index('test "packed')]
diag=(p/'public_diagnostic_tests.blood').read_text()
line=next(l for l in diag.splitlines() if l.startswith('fn archived_641('))
full=(p/'native-full-tests.blood.native').read_text()
full=full[full.index('fn archived_642('):full.index('test "native')]
text='namespace kaspa.archive_shards\n'+helpers+'\n'+line+'\n'+full
text=text.replace('ArchiveBlock','kaspa.historical_large.ArchiveBlock')
pathlib.Path(sys.argv[2]).write_text(text)
PY2
printf 'Workspace { members:["header","body","txcodec","merkle","blockbody","isolation","context","mass","digest","verification","sigcontext","utxo","commitment","wirebody","wireheader","coinbase","bootstrap","work","seq","pow","ghostdag","archive","history","boundary","windows","extended","replay","sequence","later","integrated","bridge","large","key","value","persist","journal","shards"],toolchain:"0.0.22" }\n' > "$scratch/workspace.blood"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
mkdir -p "$scratch/tmp"
export TMPDIR="$scratch/tmp" BLOOD_PKG_CACHE="$scratch/pkg-cache"
engine="${1:-vm}"
(cd "$scratch"; "${BLOOD:-blood}" check; "${BLOOD:-blood}" lint shards
  if [[ "$engine" == vm ]]; then "${BLOOD:-blood}" test shards --engine vm -k "vm " --timeout 180
  elif [[ "$engine" == native ]]; then "${BLOOD:-blood}" test shards --engine native --release --timeout 600 --show-output
  elif [[ "$engine" == privacy ]]; then
    mkdir "$scratch/attack"
    cp "$here/privacy-probe.blood.external" "$scratch/attack/probe.blood"
    printf 'Package {name:"kaspa_shards_privacy_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_utxo_state"},Dep{name:"kaspa_archive_sharded_state",caps:[.Fs]}]}\n' > "$scratch/attack/package.blood"
    sed -i 's/"shards"\]/"shards","attack"\]/' "$scratch/workspace.blood"
    if "${BLOOD:-blood}" check > "$scratch/privacy.log" 2>&1; then echo "ERROR: cross-package authority bypass compiled" >&2;exit 1;fi
    cat "$scratch/privacy.log";grep -E "rejected unbound_name|private|not exported" "$scratch/privacy.log" | grep -F seal >/dev/null
  elif [[ "$engine" != check ]]; then exit 2; fi)

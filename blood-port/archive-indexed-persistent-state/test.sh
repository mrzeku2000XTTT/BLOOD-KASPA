#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-archive-indexed-disk.XXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT
python3 "$here/../historical-indexed-state-replay/materialize.py"
mkdir "$scratch"/{history,header,body,txcodec,merkle,blockbody,isolation,context,mass,digest,verification,sigcontext,utxo,commitment,key,value,persist,journal,disk}
cp "$here"/../historical-indexed-state-replay/{package,index,replay,archive_roster}.blood "$scratch/history/"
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

for triplet in "storage-codec:key:key" "storage-value:value:value" "utxo-persistence:persist:codec,fs" "storage-journal:journal:journal,disk"; do
  IFS=: read -r src dst files <<< "$triplet"
  cp "$here/../$src/package.blood" "$scratch/$dst/"
  IFS=, read -ra parts <<< "$files"
  for f in "${parts[@]}"; do cp "$here/../$src/$f.blood" "$scratch/$dst/"; cmp "$here/../$src/$f.blood" "$scratch/$dst/$f.blood"; done
done
cp "$here"/*.blood "$scratch/disk/"
# Original actual source-only fixture subset: no modified source tx/header.
python3 - "$here/../historical-indexed-state-replay" "$scratch/disk/actual_fixture.blood" <<'PY2'
import sys,re,pathlib
p=pathlib.Path(sys.argv[1]);basic=(p/'basic_tests.blood').read_text()
helpers=basic[basic.index('fn hex_bytes'):basic.index('test "packed')]
diag=(p/'public_diagnostic_tests.blood').read_text()
full=(p/'native-full-tests.blood.native').read_text()
wanted=[l for l in (diag+'\n'+full).splitlines() if re.match(r'^fn archived_(499[1-6]|5000)\(',l)]
assert len(wanted)==7
seed=full[full.index('fn seed_4994('):full.index('fn verify_child_691(')]
text='namespace kaspa.archive_indexed_disk\n'+helpers+'\n'+'\n'.join(wanted)+'\n'+seed
text=text.replace('ArchiveBlock','kaspa.historical_indexed.ArchiveBlock')
pathlib.Path(sys.argv[2]).write_text(text)
PY2
printf 'Workspace {members:["history","header","body","txcodec","merkle","blockbody","isolation","context","mass","digest","verification","sigcontext","utxo","commitment","key","value","persist","journal","disk"],toolchain:"0.0.22"}\n' > "$scratch/workspace.blood"
mkdir -p "$scratch/tmp"
export TMPDIR="$scratch/tmp" BLOOD_PKG_CACHE="$scratch/pkg-cache" BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
cd "$scratch"
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint disk
case "${1:-vm}" in
vm) "${BLOOD:-blood}" test disk --engine vm -k "vm " --timeout 180;;
native) "${BLOOD:-blood}" test disk --engine native --release --timeout 600 --show-output;;
crash)
    cp "$here/crash-driver.blood.entry" "$scratch/disk/main.blood"
    sed -i '1s/caps:\[.Fs\]/entry:"kaspa.archive_indexed_disk.main",caps:[.Fs,.Env,.Stdio]/' "$scratch/disk/package.blood"
    "${BLOOD:-blood}" check
    "${BLOOD:-blood}" build kaspa.archive_indexed_disk.main --release -o "$scratch/archive-crash-driver"
    python3 "$here/crash.py" "$scratch/archive-crash-driver" "$scratch/crash-files" "$here/oracle.json"
    ;;
check) ;;
*) exit 2;;
esac

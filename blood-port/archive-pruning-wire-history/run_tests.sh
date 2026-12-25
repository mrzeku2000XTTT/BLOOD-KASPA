#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/archive-pruning-wire-history.XXXXXX")"
echo "Archived original pruning wire source-only workspace $scratch"
trap 'rm -rf "$scratch"' EXIT
mkdir -p "$scratch/"{header,work,pow,prune,peerheader,grpc,stream,adapter}
cp "$here"/../core-workspace/header/{package,header,hash,parse}.blood "$scratch/header/"
for f in header hash parse;do cmp "$here/../archive-pruning-finality-authority/$f.blood" "$scratch/header/$f.blood";done
cmp "$here/../pow-validation/header.blood" "$scratch/header/header.blood"
cp "$here"/../block-work/{package,work}.blood "$scratch/work/"
cp "$here"/../pow-validation/{pow,target}.blood "$scratch/pow/"
printf 'Package{name:"kaspa_public_pow_validation",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"}]}\n' > "$scratch/pow/package.blood"
cp "$here"/../archive-pruning-finality-authority/{authority,source}.blood "$scratch/prune/"
printf 'Package{name:"kaspa_archive_pruning_finality_authority",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_block_work"}]}\n' > "$scratch/prune/package.blood"
cp "$here"/../peer-header-transport/transport/wire.blood "$scratch/peerheader/"
printf 'Package{name:"kaspa_peer_header_transport",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"}]}\n' > "$scratch/peerheader/package.blood"
cp "$here"/../peer-message-stream/deps/grpc-record/*.blood "$scratch/grpc/"
for f in "$scratch/grpc/"*tests.blood;do [[ ! -f "$f" ]] || rm "$f";done
cp "$here"/../peer-message-stream/stream/envelope.blood "$scratch/stream/"
printf 'Package{name:"kaspa_peer_message_stream",src:".",caps:[],deps:[Dep{name:"kaspa_grpc_record"}]}\n' > "$scratch/stream/package.blood"
cp "$here"/{package,authority,expected,oracle_tests}.blood "$scratch/adapter/"
python "$here/materialize.py"
if [[ "${ENGINE:-vm}" == native ]];then
 python "$here/../archive-pruning-finality-authority/materialize.py"
 cp "$here/native_tests.blood" "$scratch/adapter/"
fi
python "$here/stage.py" "$scratch" "${ENGINE:-vm}"
printf 'Workspace{members:["header","work","pow","prune","peerheader","grpc","stream","observer","adapter"],toolchain:"0.0.22"}\n' > "$scratch/workspace.blood"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
if [[ "${ENGINE:-vm}" == privacy ]];then python "$here/privacy_tests.py" "$scratch";exit 0;fi
(cd "$scratch";blood check adapter;blood lint adapter;blood test adapter --engine "${ENGINE:-vm}" --timeout 600)

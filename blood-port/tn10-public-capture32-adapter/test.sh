#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-capture32-wire.XXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT
mkdir -p "$scratch/"{header,txcodec,merkle,body,wire-header,wire-body,grpc,envelope,validation,body-validation,adapter}
P="$here/../peer-block-body-transport"
for f in header hash parse;do cmp "$here/../core-workspace/header/$f.blood" "$P/deps/peer-header/deps/header-parser/$f.blood";done
for f in tx blake2 blake3;do cmp "$here/../core-workspace/txcodec/$f.blood" "$P/deps/transaction-codec/$f.blood";done
for f in tree branch;do cmp "$here/../core-workspace/merkle/$f.blood" "$P/deps/merkle/$f.blood";done
cp "$here"/../core-workspace/header/{package,header,hash,parse}.blood "$scratch/header/"
cp "$here"/../core-workspace/txcodec/{package,tx,blake2,blake3}.blood "$scratch/txcodec/"
cp "$here"/../core-workspace/merkle/{package,branch,tree}.blood "$scratch/merkle/"
cp "$here"/../core-workspace/body/{package,parse}.blood "$scratch/body/"
sed -E 's/, source: \.Path \{ path: "[^"]+" \}//g; s/blood_kaspa_tx_hash_lab/kaspa_txcodec/g' "$P/body/package.blood" > "$scratch/wire-body/package.blood"
cp "$P/body/wire.blood" "$scratch/wire-body/"
sed -E 's/, source: \.Path \{ path: "[^"]+" \}//g' "$P/deps/peer-header/transport/package.blood" > "$scratch/wire-header/package.blood"
cp "$P/deps/peer-header/transport/wire.blood" "$scratch/wire-header/"
cp "$here"/../peer-message-stream/deps/grpc-record/{package,record}.blood "$scratch/grpc/"
cp "$here"/../peer-message-stream/stream/envelope.blood "$scratch/envelope/"
printf 'Package {name:"kaspa_peer_message_stream",src:".",caps:[],deps:[Dep{name:"kaspa_grpc_record"}]}\n' > "$scratch/envelope/package.blood"
cp "$here"/../transaction-validation/{package,validation}.blood "$scratch/validation/"
cp "$here"/../block-body-validation/{package,body_isolation}.blood "$scratch/body-validation/"
cp "$here"/{package,producer_wire_tests}.blood "$scratch/adapter/"
printf 'Workspace {members:["header","txcodec","merkle","body","wire-header","wire-body","grpc","envelope","validation","body-validation","adapter"],toolchain:"0.0.22"}\n' > "$scratch/workspace.blood"
mkdir "$scratch/tmp";export TMPDIR="$scratch/tmp" BLOOD_PKG_CACHE="$scratch/pkg-cache" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
cd "$scratch"
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint adapter
"${BLOOD:-blood}" test adapter --engine "${1:-vm}" --timeout 180

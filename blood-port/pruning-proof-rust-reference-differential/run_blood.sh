#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")"&&pwd)"
engine="$1";stage="$(realpath "$2")"
python3 "$here/generate_blood.py" --check --rust-stage "$stage"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-pruning-rust.XXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT
mkdir "$scratch"/{header,pow,work,adapter,tmp}
hp="$here/../core-workspace/header"
cp "$hp"/{package,header,hash,parse}.blood "$scratch/header/"
cmp "$hp/header.blood" "$here/../pow-validation/header.blood"
cp "$here"/../pow-validation/{pow,target}.blood "$scratch/pow/"
printf 'Package {name:"kaspa_public_pow_validation",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"}]}\n' > "$scratch/pow/package.blood"
cp "$here"/../block-work/{package,work}.blood "$scratch/work/"
prior="$here/../scalable-pruning-proof-context"
for spec in 'context.blood 6cf53a389bfcdc191abd29260bd95497347b11d78da8689fa4b4a6063764158e' 'apply.blood 73bcbf772d6981992e781701ee3002b29a70363d44100b987dc523f736919913' 'coloring.blood 935754914b47713b25c3bcc37b37d3bb7cab563e50a2e59db4b161d8bc2304b8';do
 read -r f sum <<<"$spec"; (cd "$prior";printf '%s  %s\n' "$sum" "$f"|sha256sum -c -);cp "$prior/$f" "$scratch/adapter/"
done
cp "$prior/package.blood" "$scratch/adapter/"
builder="$here/../archive-pruning-proof-descriptor-builder"
(cd "$builder";printf '5ab1e7f84cf5f34153407b4e03c91e604e8dfd46eaad1ddec73fdc4851b5a218  builder.blood\n'|sha256sum -c -)
cp "$builder"/{builder,controls_tests}.blood "$scratch/adapter/"
cp "$here"/compact_mls.blood "$scratch/adapter/"
if [ "$engine" = native ];then
 python3 - "$prior" "$scratch/archive-source.bin" <<'PY'
from pathlib import Path
import json,hashlib,gzip,base64,sys
p=Path(sys.argv[1])/'checkpoints';q=(p/'manifest.json').read_bytes();sha=lambda x:hashlib.sha256(x).hexdigest()
assert sha(q)=='3c9f27180f065e9f11b58188a94eeedb22a5409285883e89c018a931caca90a5';m=json.loads(q)
parts=[]
for c in m['chunks']:
 b=(p/c['file']).read_bytes();assert sha(b)==c['sha256'] and len(b)==c['bytes'];parts.append(b''.join(b.split()))
b=gzip.decompress(base64.b64decode(b''.join(parts),validate=True));assert len(b)==m['raw_bytes'] and sha(b)==m['raw_sha256']=='27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2';Path(sys.argv[2]).write_bytes(b)
PY
 cp "$here/native_tests.blood" "$scratch/adapter/"
fi
printf 'Workspace {members:["header","pow","work","adapter"],toolchain:"0.0.22"}\n' > "$scratch/workspace.blood"
export TMPDIR="$scratch/tmp" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 BLOOD_PKG_CACHE="$scratch/pkg-cache"
cd "$scratch"
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint adapter
if [ "$engine" = privacy ];then
 mkdir rogue
 printf 'Package {name:"untrusted_consumer",src:".",caps:[],deps:[Dep{name:"kaspa_scalable_pruning_proof_context"}]}\n' > rogue/package.blood
 printf 'Workspace {members:["header","pow","work","adapter","rogue"],toolchain:"0.0.22"}\n' > workspace.blood
 probe(){ local code="$1" witness="$2";printf 'namespace external.forgery\n%s\n' "$code" > rogue/probe.blood
 if "${BLOOD:-blood}" check >result.log 2>&1;then echo unexpected_success >&2;exit 1;fi
 grep -F "$witness" result.log; }
 probe 'pub fn forge(g:kaspa.scalable_proof.Geometry)->kaspa.scalable_proof.ArchivedCompactProof{kaspa.scalable_proof.ArchivedCompactProof{source:[],point:0,relay:1,descriptor:[],geometry:g}}' 'privacy_violation'
 probe 'pub fn mutate(mut p:kaspa.scalable_proof.ArchivedCompactProof){p.relay=1}' 'sealed_field_write: relay'
 echo 'verified 2 external privacy refusals'
elif [ "$engine" != check ];then
 "${BLOOD:-blood}" test adapter --engine "$engine" --timeout 600
fi

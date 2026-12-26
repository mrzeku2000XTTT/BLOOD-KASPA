#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-archive-descriptor.XXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT
mkdir "$scratch"/{header,pow,work,adapter,tmp}
hp="$here/../core-workspace/header"
cp "$hp"/{package,header,hash,parse}.blood "$scratch/header/"
for f in header;do cmp "$hp/$f.blood" "$here/../pow-validation/$f.blood";done
cp "$here"/../pow-validation/{pow,target}.blood "$scratch/pow/"
printf 'Package {name:"kaspa_public_pow_validation",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"}]}\n' > "$scratch/pow/package.blood"
cp "$here"/../block-work/{package,work}.blood "$scratch/work/"
prior="$here/../scalable-pruning-proof-context"
for spec in 'context.blood 6cf53a389bfcdc191abd29260bd95497347b11d78da8689fa4b4a6063764158e' 'apply.blood 73bcbf772d6981992e781701ee3002b29a70363d44100b987dc523f736919913' 'coloring.blood 935754914b47713b25c3bcc37b37d3bb7cab563e50a2e59db4b161d8bc2304b8';do
 read -r f sum <<<"$spec"; (cd "$prior";printf '%s  %s\n' "$sum" "$f"|sha256sum -c -);cp "$prior/$f" "$scratch/adapter/"
done
cp "$prior/package.blood" "$scratch/adapter/"
cp "$here"/{builder,controls_tests,expected_tests}.blood "$scratch/adapter/"
if [ "${1:-vm}" = native ];then
 python3 "$prior/materialize.py"
 cp "$prior"/archive-source.bin "$scratch/"
 cp "$here"/native_tests.blood "$scratch/adapter/"
fi
printf 'Workspace {members:["header","pow","work","adapter"],toolchain:"0.0.22"}\n' > "$scratch/workspace.blood"
export TMPDIR="$scratch/tmp" BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 BLOOD_PKG_CACHE="$scratch/pkg-cache"
cd "$scratch"
if [ "${1:-vm}" = privacy ];then
 mkdir rogue
 printf 'Package {name:"untrusted_consumer",src:".",caps:[],deps:[Dep{name:"kaspa_scalable_pruning_proof_context"}]}\n' > rogue/package.blood
 printf 'Workspace {members:["header","pow","work","adapter","rogue"],toolchain:"0.0.22"}\n' > workspace.blood
 probe(){ local code="$1" witness="$2";printf 'namespace external.forgery\n%s\n' "$code" > rogue/probe.blood
   if "${BLOOD:-blood}" check > result.log 2>&1;then echo unexpected_success >&2;exit 1;fi
   cat result.log;grep -F "$witness" result.log >/dev/null
 }
 probe 'pub fn forge()->kaspa.scalable_proof.ArchiveDescriptor{kaspa.scalable_proof.ArchiveDescriptor{source:[],point:602,relay:1052,previous:.None,levels:[],digest:[]}}' 'privacy_violation'
 probe 'pub fn forge(mut a:kaspa.scalable_proof.ArchiveDescriptor){a.levels=[]}' 'sealed_field_write: levels'
 probe 'pub fn hidden(s:kaspa.scalable_proof.Source)->Result<Vec<u64>,kaspa.scalable_proof.BuildError>{kaspa.scalable_proof.builder_past(s)}' 'unbound_name: kaspa.scalable_proof.builder_past'
 echo 'verified 3 external privacy refusals'
 exit 0
fi
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint adapter
if [ "${1:-vm}" != check ];then "${BLOOD:-blood}" test adapter --engine "${1:-vm}" --timeout 300;fi

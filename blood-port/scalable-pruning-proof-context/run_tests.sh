#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/blood-scalable-proof.XXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT
mkdir "$scratch"/{header,pow,work,adapter,tmp}
hp="$here/../core-workspace/header"
cp "$hp"/{package,header,hash,parse}.blood "$scratch/header/"
for f in header;do cmp "$hp/$f.blood" "$here/../pow-validation/$f.blood";done
cp "$here"/../pow-validation/{pow,target}.blood "$scratch/pow/"
printf 'Package {name:"kaspa_public_pow_validation",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"}]}\n' > "$scratch/pow/package.blood"
cp "$here"/../block-work/{package,work}.blood "$scratch/work/"
cp "$here"/{package,context,apply,coloring,controls_tests,current_fixture}.blood "$scratch/adapter/"
if [ "${1:-vm}" = native ];then
 python3 "$here/materialize.py"
 cp "$here"/archive-source.bin "$scratch/"
 cp "$here"/native_full_tests.blood "$scratch/adapter/"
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
 probe 'pub fn forge()->kaspa.scalable_proof.Source{kaspa.scalable_proof.Source{scope:.OriginalCustom450SkipPow,pin:[],rows:[],genesis:0}}' 'privacy_violation'
 probe 'pub fn forge(g:kaspa.scalable_proof.Geometry)->kaspa.scalable_proof.Geometry{kaspa.scalable_proof.Geometry{scope:.CurrentTn10FixedPowGeometry,source:[],point:0,levels:[],digest:[]}}' 'privacy_violation'
 probe 'pub fn forge(s:kaspa.scalable_proof.Source)->Result<kaspa.scalable_proof.Geometry,kaspa.scalable_proof.Error>{kaspa.scalable_proof.geometry(s,0,[],true)}' 'unbound_name: kaspa.scalable_proof.geometry'
 probe 'pub fn forge(mut a:kaspa.scalable_proof.ArchiveApply,r:kaspa.scalable_proof.ApplyReport){a.report=r}' 'sealed_field_write: report'
 echo 'verified 4 external privacy refusals'
 exit 0
fi
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint adapter
if [ "${1:-vm}" != check ];then "${BLOOD:-blood}" test adapter --engine "${1:-vm}" --timeout 300;fi

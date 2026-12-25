#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; p="$here/.."
base="$(mktemp -d "${TMPDIR:-/tmp}/blood-archive-template.XXXXXX")"
trap 'if [[ "${KEEP_TEMPLATE_WORKSPACE:-0}" != 1 ]];then rm -rf -- "$base";fi' EXIT
export TMPDIR="$base" BLOOD_PKG_CACHE="$base/pkg-cache" BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
python3 "$here/generate.py" --check
python3 "$here/stage_workspace.py" | tee "$base/stage.log"
ws="$(sed -n 's/^Template review source-only test workspace: //p' "$base/stage.log")"
[[ "$ws" == "$base"/blood-continuous-advance.* && -d "$ws" ]]
cd "$ws"
"${BLOOD:-blood}" check template
"${BLOOD:-blood}" lint template
"${BLOOD:-blood}" test template --engine vm -k 'vm ' --timeout 180
"${BLOOD:-blood}" test template --engine native --release --timeout 1200
mkdir probe
cat >probe/package.blood <<'EOF2'
Package{name:"archive_template_external_probe",src:".",caps:[],deps:[Dep{name:"kaspa_archive_mining_template_review"}]}
EOF2
sed -i 's/"template"\]/"template","probe"]/' workspace.blood
probe_one(){
 local name="$1" code="$2"
 printf 'namespace archive_template_external\n%s\n' "$code" > probe/probe.blood
 if "${BLOOD:-blood}" check > probe-result.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' probe-result.log >/dev/null || ! grep -F 'probe/probe.blood' probe-result.log >/dev/null;then cat probe-result.log;exit 1;fi
 echo "$name: refused";cat probe-result.log
}
probe_one original_internal 'pub fn attempt(p:kaspa.archive_template.Original)->u64{p.row}'
probe_one template_internal 'pub fn attempt(p:kaspa.archive_template.Template)->Vec<u8>{p.header}'
probe_one template_forgery 'pub fn attempt(p:kaspa.archive_template.Original)->kaspa.archive_template.Template{kaspa.archive_template.Template{source:p,header:[],transactions:[],ids:[],full_hashes:[],coinbase_values:[],candidate_fees:[],mergeset_fees:[],has_red_reward:false}}'
probe_one private_coinbase 'pub fn attempt(){let _=kaspa.archive_template.make_coinbase(0,0)}'
echo 'All 4 external privacy probes refused compilation.'

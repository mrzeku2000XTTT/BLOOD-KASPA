#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d headerbound -a ! -e probe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood;rm -rf probe probe.log' EXIT
mkdir probe
cat > probe/package.blood <<'PKG'
Package{name:"external_headerbound_probe",src:".",caps:[],deps:[Dep{name:"kaspa_header_bound_lane_context"},Dep{name:"kaspa_archive_pruning_finality_authority"},Dep{name:"kaspa_covenant_lane_body_guard"}]}
PKG
sed -i 's/members:\[/members:["probe",/' workspace.blood
printf 'namespace external_headerbound_probe\npub fn positive(b:kaspa.header_bound_lane.Bound){let _=kaspa.header_bound_lane.summary(b);let _=kaspa.header_bound_lane.review_finality(b,.None)}\n' > probe/attempt.blood
"${BLOOD:-blood}" check probe
probe_one(){
 local name="$1" expected="$2" code="$3" ns="${4:-external_headerbound_probe}"
 printf 'namespace %s\n%s\n' "$ns" "$code" > probe/attempt.blood
 if "${BLOOD:-blood}" check probe > probe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei "$expected" probe.log >/dev/null || ! grep -F 'probe/attempt.blood' probe.log >/dev/null;then cat probe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one sealed_header 'sealed_field_read' 'pub fn attempt(b:kaspa.header_bound_lane.Bound){let _=b.header.clone()}'
probe_one sealed_body 'sealed_field_read' 'pub fn attempt(b:kaspa.header_bound_lane.Bound){let _=b.body.clone()}'
probe_one forged_binding 'priv struct literal|sealed_field_(construct|write)' 'pub fn attempt(h:kaspa.header.Header,b:kaspa.covenant_lane_body.BodyReview)->kaspa.header_bound_lane.Bound{kaspa.header_bound_lane.Bound{id:[],header:h.clone(),body:b.clone()}}'
probe_one same_namespace_spoof 'sealed_field_read' 'pub fn attempt(b:kaspa.header_bound_lane.Bound){let _=b.header.clone()}' kaspa.header_bound_lane
echo '4/4 external header/body private binding and spoof attempts refused'

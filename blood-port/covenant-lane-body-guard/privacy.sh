#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d guard -a ! -e probe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood;rm -rf probe probe.log' EXIT
mkdir probe
cat > probe/package.blood <<'PKG'
Package{name:"external_body_guard_probe",src:".",caps:[],deps:[Dep{name:"kaspa_covenant_lane_body_guard"}]}
PKG
sed -i 's/members:\[/members:["probe",/' workspace.blood
printf 'namespace external_body_guard_probe\npub fn positive(r:kaspa.covenant_lane_body.BodyReview){let _=kaspa.covenant_lane_body.summary(r)}\n' > probe/attempt.blood
"${BLOOD:-blood}" check probe
probe_one(){
 local name="$1" expected="$2" code="$3" ns="${4:-external_body_guard_probe}"
 printf 'namespace %s\n%s\n' "$ns" "$code" > probe/attempt.blood
 if "${BLOOD:-blood}" check probe > probe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei "$expected" probe.log >/dev/null || ! grep -F 'probe/attempt.blood' probe.log >/dev/null;then cat probe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one sealed_body 'sealed_field_read' 'pub fn attempt(r:kaspa.covenant_lane_body.BodyReview){let _=r.txs.clone()}'
probe_one forged_body 'priv struct literal|sealed_field_(construct|write)' 'pub fn attempt()->kaspa.covenant_lane_body.BodyReview{kaspa.covenant_lane_body.BodyReview{declared_merkle:[],totals:kaspa.covenant_lane_body.Totals{compute:0,transient:0,storage_commitment:0},txs:[],lanes:[]}}'
probe_one private_aggregate 'unbound_name.*mass_and_lanes|privacy_violation.*mass_and_lanes|unbound_name: kaspa.covenant_lane_body' 'pub fn attempt(){let _=kaspa.covenant_lane_body.mass_and_lanes([],kaspa.covenant_lane_body.default_limits())}'
probe_one same_namespace_spoof 'sealed_field_read' 'pub fn attempt(r:kaspa.covenant_lane_body.BodyReview){let _=r.txs.clone()}' kaspa.covenant_lane_body
echo '4/4 external body token and private aggregate bypass probes refused compilation'

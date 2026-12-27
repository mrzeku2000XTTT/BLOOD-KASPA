#!/usr/bin/env bash
set -euo pipefail
: "${BLOOD:?}" "${QUERY_DB:?}"
mkdir probe
cat >probe/package.blood <<'PROBE'
Package{name:"wallet_query_visibility_probe",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_wallet_readonly_cli",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_tn10_native_node",caps:[.Fs]}]}
PROBE
sed -i 's/"wallet-bridge"\]/"wallet-bridge","probe"]/' workspace.blood
probe_one(){
 local name="$1" code="$2"
 printf 'namespace wallet_query_external\n%s\n' "$code" >probe/probe.blood
 if "$BLOOD" --db "$QUERY_DB" check >probe-result.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' probe-result.log >/dev/null || ! grep -F 'probe/probe.blood' probe-result.log >/dev/null;then cat probe-result.log;exit 1;fi
 echo "$name: refused";cat probe-result.log
}
printf 'namespace wallet_query_external\npub fn attempt()->bool{kaspa.wallet_cli.parse_network("devnet").is_some()}\n' >probe/probe.blood
"$BLOOD" --db "$QUERY_DB" check
echo 'Public wallet parse_network positive control: accepted.'
probe_one private_verified_file 'pub fn attempt(){let _=kaspa.wallet_cli.verified_export_file()}'
probe_one private_query_file 'pub fn attempt(){let _=kaspa.wallet_cli.query_export_file()}'
probe_one private_response_encoder 'pub fn attempt(){let _=kaspa.wallet_cli.query_balance_wire([])}'
probe_one private_index_sum 'pub fn attempt(){let _=kaspa.wallet_cli.query_sums()}'
echo 'All 4 external privacy probes refused compilation.'

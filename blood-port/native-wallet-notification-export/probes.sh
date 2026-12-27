#!/usr/bin/env bash
set -euo pipefail
: "${BLOOD:?}" "${VERIFY_DB:?}"
# Compile-only outsiders; never execute a forged program.
mkdir probe
cat >probe/package.blood <<'PROBE'
Package{name:"wallet_export_visibility_probe",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_wallet_readonly_cli",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_tn10_native_node",caps:[.Fs]}]}
PROBE
sed -i 's/"wallet-bridge"\]/"wallet-bridge","probe"]/' workspace.blood
probe_one(){
 local name="$1" code="$2"
 printf 'namespace wallet_export_external\n%s\n' "$code" >probe/probe.blood
 if "$BLOOD" --db "$VERIFY_DB" check >probe-result.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' probe-result.log >/dev/null || ! grep -F 'probe/probe.blood' probe-result.log >/dev/null;then cat probe-result.log;exit 1;fi
 echo "$name: refused";cat probe-result.log
}
probe_one opaque_current_constructor 'pub fn attempt(s:kaspa.tn10_native_node.Snapshot)->kaspa.wallet_cli.Current{kaspa.wallet_cli.Current{node:s}}'
probe_one opaque_archive_field 'pub fn attempt(a:kaspa.wallet_cli.Archive)->u64{a.revision}'
probe_one private_source_helper 'pub fn attempt(){let _=kaspa.wallet_cli.archive_fixture(5000)}'
probe_one private_export_projection 'pub fn attempt(){let _=kaspa.wallet_cli.export_projection()}'
probe_one private_wire_export 'pub fn attempt(){let _=kaspa.wallet_cli.wire_export([])}'
echo 'All 5 external privacy probes refused compilation.'

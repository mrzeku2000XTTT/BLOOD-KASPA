#!/usr/bin/env bash
set -euo pipefail
: "${BLOOD:?}" "${EVENT_STAGE:?}" "${REDUCER_SOURCE:?}" "${BRIDGE_SOURCE:?}" "${ORDER_SOURCE:?}" "${SCAN_SOURCE:?}"
: "${OLD_PREFIX:?}" "${NEW_PREFIX:?}" "${TN10_PREFIX:?}" "${WALLET_MANIFEST:?}" "${EVENT_RECEIPT:?}"
h="$(cd "$(dirname "$0")" && pwd)"
s="$(mktemp -d "${TMPDIR:-/tmp}/wallet-reconcile-cli.XXXXXX")"
echo "Fresh augmented wallet-only stage: $s"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 TMPDIR="$s" BLOOD_PKG_CACHE="$s/pkg-cache"
python3 "$h/stage.py" "$EVENT_STAGE" "$REDUCER_SOURCE" "$BRIDGE_SOURCE" "$ORDER_SOURCE" "$SCAN_SOURCE" "$s/ws"
cd "$s/ws"
"$BLOOD" --db "$s/db" check
"$BLOOD" --db "$s/db" lint wallet-cli
"$BLOOD" --db "$s/db" test wallet-cli --engine vm -k 'vm ' --timeout 180
"$BLOOD" --db "$s/db" test wallet-cli --engine native --release --timeout 180
"$BLOOD" --db "$s/db" build kaspa.wallet_cli.main --release -o "$s/blood-wallet-reconcile"
python3 "$h/verify_cli.py" "$s/blood-wallet-reconcile" "$OLD_PREFIX" "$NEW_PREFIX" "$TN10_PREFIX" "$WALLET_MANIFEST" "$EVENT_RECEIPT"
# Compile-only outsider checks: no forged program is run.
mkdir probe
cat >probe/package.blood <<'PROBE'
Package{name:"wallet_cli_visibility_probe",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_wallet_readonly_cli",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_tn10_native_node",caps:[.Fs]}]}
PROBE
sed -i 's/"wallet-bridge"\]/"wallet-bridge","probe"]/' workspace.blood
probe_one(){
 local name="$1" code="$2"
 printf 'namespace wallet_cli_external\n%s\n' "$code" >probe/probe.blood
 if "$BLOOD" --db "$s/db" check >probe-result.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' probe-result.log >/dev/null || ! grep -F 'probe/probe.blood' probe-result.log >/dev/null;then cat probe-result.log;exit 1;fi
 echo "$name: refused";cat probe-result.log
}
probe_one opaque_current_constructor 'pub fn attempt(s:kaspa.tn10_native_node.Snapshot)->kaspa.wallet_cli.Current{kaspa.wallet_cli.Current{node:s}}'
probe_one opaque_archive_field 'pub fn attempt(a:kaspa.wallet_cli.Archive)->u64{a.revision}'
probe_one private_source_helper 'pub fn attempt(){let _=kaspa.wallet_cli.archive_fixture(5000)}'
probe_one private_event_snapshot 'pub fn attempt(){let _=kaspa.wallet_cli.event_snapshot("not-live",4996,["invalid"])}'
probe_one private_reconcile_projection 'pub fn attempt(){let _=kaspa.wallet_cli.reconcile_projection()}'
echo "All 5 external privacy probes refused compilation."

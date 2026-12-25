#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
p="$here/.."
# Use the already vetted canonical source-only startup staging, not duplicate
# incompatible namespaces or modify any prior package/production checkout.
base="$(mktemp -d "${TMPDIR:-/tmp}/blood-wallet-cli.XXXXXX")"
trap 'if [[ "${KEEP_WALLET_WORKSPACE:-0}" != 1 ]];then rm -rf -- "$base";fi' EXIT
export TMPDIR="$base"
python3 "$p/historical-indexed-state-replay/materialize.py"
CHECK_ONLY=1 KEEP_WORKSPACE=1 "$p/tn10-native-node/test.sh" | tee "$base/stage.log"
scratch="$(sed -n 's/^TN10 unified native node source-only workspace: //p' "$base/stage.log")"
[[ "$scratch" == "$base"/blood-tn10-native-node.* && -d "$scratch" ]]
export TMPDIR="$scratch/tmp" BLOOD_PKG_CACHE="$scratch/pkg-cache" BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
cd "$scratch"
# Build real prior native node executable for independent subprocess tests.
"${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$base/blood-tn10-node"
# Wallet application links only the existing sealed query library, not its
# mutable CLI implementation. Copy independently verified actual fixtures.
mkdir wallet wallet-cli address
cp "$p/wallet-readonly-context/"{package,wallet}.blood wallet/
cp "$p/core-workspace/address/"{package,address}.blood address/
cp "$here"/*.blood wallet-cli/
python3 "$here/generate.py" --check --emit wallet-cli --native-fixture native-node/native_fixture.blood
rm native-node/entry.blood native-node/tests.blood native-node/native_fixture.blood
sed -i 's/entry:"kaspa.tn10_native_node.main",//;s/caps:\[.Fs,.Env,.Stdio\],test_caps:\[.Fs,.Env\]/caps:[.Fs]/' native-node/package.blood
sed -i 's/"native-node"\]/"native-node","wallet","address","wallet-cli"]/' workspace.blood
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint wallet-cli
"${BLOOD:-blood}" test wallet-cli --engine vm -k 'vm ' --timeout 180
"${BLOOD:-blood}" test wallet-cli --engine native --release --timeout 180
"${BLOOD:-blood}" build kaspa.wallet_cli.main --release -o "$base/blood-wallet-readonly"
# Separate writer only for smoke setup; production executable already built.

cp wallet-cli/entry.blood "$base/read-only-entry.blood.saved"
sed -i '/^pub fn main()/d' wallet-cli/entry.blood
sed 's/pub fn provision_main()/pub fn main()/' "$here/provision.blood.test-only" > wallet-cli/provision_driver.blood
"${BLOOD:-blood}" build kaspa.wallet_cli.main --release -o "$base/archive-test-provision"
rm wallet-cli/provision_driver.blood
mv "$base/read-only-entry.blood.saved" wallet-cli/entry.blood
python3 "$here/smoke.py" "$base/blood-wallet-readonly" "$base/blood-tn10-node" "$base/archive-test-provision" "$base" "$here/fixture-manifest.json"
# Compile-only external caller probes; no forged program executes.
mkdir probe
cat > probe/package.blood <<'EOF2'
Package{name:"wallet_cli_visibility_probe",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_wallet_readonly_cli",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_tn10_native_node",caps:[.Fs]}]}
EOF2
sed -i 's/"wallet-cli"\]/"wallet-cli","probe"]/' workspace.blood
probe_one(){
 local name="$1" code="$2"
 printf 'namespace wallet_cli_external\n%s\n' "$code" > probe/probe.blood
 if "${BLOOD:-blood}" check > probe-result.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' probe-result.log >/dev/null || ! grep -F 'probe/probe.blood' probe-result.log >/dev/null;then cat probe-result.log;exit 1;fi
 echo "$name: refused";cat probe-result.log
}
probe_one opaque_current_constructor 'pub fn attempt(s:kaspa.tn10_native_node.Snapshot)->kaspa.wallet_cli.Current{kaspa.wallet_cli.Current{node:s}}'
probe_one opaque_archive_field 'pub fn attempt(a:kaspa.wallet_cli.Archive)->u64{a.revision}'
probe_one private_source_helper 'pub fn attempt(){let _=kaspa.wallet_cli.archive_fixture(5000)}'
echo 'All 3 external privacy probes refused compilation.'
if [[ "${KEEP_WALLET_WORKSPACE:-0}" == 1 ]];then echo "Read-only CLI executable retained at $base/blood-wallet-readonly";fi

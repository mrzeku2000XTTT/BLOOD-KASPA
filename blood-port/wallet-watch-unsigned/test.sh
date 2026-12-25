#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)";p="$here/.."
base="$(mktemp -d "${TMPDIR:-/tmp}/blood-wallet-plan.XXXXXX")"
trap 'if [[ "${KEEP_WALLET_PLAN_WORKSPACE:-0}" != 1 ]];then rm -rf -- "$base";fi' EXIT
export TMPDIR="$base"
python3 "$p/historical-indexed-state-replay/materialize.py"
CHECK_ONLY=1 KEEP_WORKSPACE=1 "$p/tn10-native-node/test.sh" | tee "$base/stage.log"
scratch="$(sed -n 's/^TN10 unified native node source-only workspace: //p' "$base/stage.log")"
[[ "$scratch" == "$base"/blood-tn10-native-node.* && -d "$scratch" ]]
export TMPDIR="$scratch/tmp" BLOOD_PKG_CACHE="$scratch/pkg-cache" BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
cd "$scratch"
"${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$base/blood-tn10-node"
# Exact previously verified wallet fixture setup staging. Only the test-only
# archive writer builds here, not a mutation-capable library in the planner.
mkdir wallet wallet-cli address
cp "$p/wallet-readonly-context/"{package,wallet}.blood wallet/
cp "$p/core-workspace/address/"{package,address}.blood address/
cp "$p/wallet-readonly-cli/"{package,wallet_cli,entry}.blood wallet-cli/
python3 "$p/wallet-readonly-cli/generate.py" --check --emit wallet-cli --native-fixture native-node/native_fixture.blood
rm native-node/{entry,tests,native_fixture}.blood
sed -i 's/entry:"kaspa.tn10_native_node.main",//;s/caps:\[.Fs,.Env,.Stdio\],test_caps:\[.Fs,.Env\]/caps:[.Fs]/' native-node/package.blood
sed -i 's/"native-node"\]/"native-node","wallet","address","wallet-cli"]/' workspace.blood
sed -i '/^pub fn main()/d' wallet-cli/entry.blood
sed 's/pub fn provision_main()/pub fn main()/' "$p/wallet-readonly-cli/provision.blood.test-only" > wallet-cli/provision_driver.blood
"${BLOOD:-blood}" build kaspa.wallet_cli.main --release -o "$base/archive-test-provision"
rm wallet-cli/provision_driver.blood
# New independent package reuses exact original public source fixture
# generators and prior read-only query library. No source changes elsewhere.
mkdir wallet-plan rpc-admission mempool script-validator
cp "$here/"*.blood wallet-plan/
cp "$p/rpc-transaction-admission/"{package,rpc,dependencies}.blood rpc-admission/
cp "$p/mempool-validation/"{package,mempool,policy}.blood mempool/
cp "$p/script-validation/"{package,script}.blood script-validator/
python3 "$here/generate.py" --check --emit wallet-plan --wallet-stage wallet-cli
rm wallet-cli/{archive_fixture,current_fixture,entry}.blood
sed -i 's/entry:"kaspa.wallet_cli.main",//;s/caps:\[.Fs,.Env,.Stdio\],test_caps:\[\]/caps:[.Fs]/' wallet-cli/package.blood
sed -i 's/"wallet-cli"\]/"wallet-cli","wallet-plan","rpc-admission","mempool","script-validator"]/' workspace.blood
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint wallet-plan
"${BLOOD:-blood}" test wallet-plan --engine vm -k 'vm ' --timeout 180
"${BLOOD:-blood}" test wallet-plan --engine native --release --timeout 600
"${BLOOD:-blood}" build kaspa.wallet_plan.main --release -o "$base/blood-wallet-watch-unsigned"
python3 "$here/smoke.py" "$base/blood-wallet-watch-unsigned" "$base/blood-tn10-node" "$base/archive-test-provision" "$base" "$here/fixture-manifest.json"
mkdir probe
cat > probe/package.blood <<'EOF2'
Package{name:"wallet_plan_external_probe",src:".",caps:[.Fs,.Env,.Stdio],
 deps:[Dep{name:"kaspa_wallet_watch_unsigned",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_wallet_readonly_context"}]}
EOF2
sed -i 's/"script-validator"\]/"script-validator","probe"]/' workspace.blood
probe_one(){
 local name="$1" code="$2"
 printf 'namespace wallet_plan_external\n%s\n' "$code" > probe/probe.blood
 if "${BLOOD:-blood}" check > probe-result.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' probe-result.log >/dev/null || ! grep -F 'probe/probe.blood' probe-result.log >/dev/null;then cat probe-result.log;exit 1;fi
 echo "$name: refused";cat probe-result.log
}
probe_one watch_forge 'pub fn attempt()->kaspa.wallet_plan.Watch{kaspa.wallet_plan.Watch{network:.Devnet,addresses:["invalid"]}}'
probe_one eligible_access 'pub fn attempt(e:kaspa.wallet_plan.Eligible)->u64{e.total}'
probe_one plan_access 'pub fn attempt(p:kaspa.wallet_plan.Plan)->u64{p.fee}'
probe_one private_archive_issuer 'pub fn attempt(){let _=kaspa.wallet_plan.archive_fixture(5000)}'
echo 'All 4 external privacy probes refused compilation.'
if [[ "${KEEP_WALLET_PLAN_WORKSPACE:-0}" == 1 ]];then echo "Read-only planner retained at $base/blood-wallet-watch-unsigned";fi

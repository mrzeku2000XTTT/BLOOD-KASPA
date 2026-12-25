#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
p="$here/.."
base="$(mktemp -d "${TMPDIR:-/tmp}/blood-wallet-rpc.XXXXXX")"
echo "Private workspace created"
trap 'if [[ "${KEEP_WALLET_RPC_WORKSPACE:-0}" != 1 ]];then rm -rf -- "$base";fi' EXIT
mkdir "$base/ws"
# Reuse exact upstream integrated local node staging and validate every
# existing source pin. Source and prior packages unchanged.
python3 - "$p" "$base/ws" <<'PY'
import sys,importlib.util
from pathlib import Path
p=Path(sys.argv[1]);root=Path(sys.argv[2]);d=p/'tn10-native-loopback-node'
spec=importlib.util.spec_from_file_location('integrated_prior',d/'verify_integration.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
m.provenance(False);m.stage(root);m.stage_manifest(root,False)
PY
cd "$base/ws"
mkdir -p "$base/tmp";export TMPDIR="$base/tmp" BLOOD_PKG_CACHE="$base/pkg-cache" BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
"${BLOOD:-blood}" --db "$base/server-db" build kaspa.tn10_native_node.main --release -o "$base/native-node"
# Standalone client workspace links only official verified runtime + public
# address codec, not the running node's private authority libraries.
mkdir -p "$base/client/address" "$base/client/wallet-rpc"
cp -r "$p/peer-grpc-transport/pkg" "$base/client/"
cp "$p/peer-grpc-transport/LICENSE" "$base/client/"
cp "$p/core-workspace/address/"{package,address}.blood "$base/client/address/"
cp "$here/"*.blood "$base/client/wallet-rpc/"
python3 "$here/generate.py" --check
cat > "$base/client/workspace.blood" <<'EOF2'
Workspace {members:["pkg/grpc","pkg/http","pkg/proto","pkg/schedule","pkg/tls","pkg/tls/io","pkg/verify","address","wallet-rpc"],toolchain:"0.0.22"}
EOF2
cd "$base/client"
"${BLOOD:-blood}" --db "$base/client-db" check wallet-rpc
"${BLOOD:-blood}" --db "$base/client-db" lint wallet-rpc
"${BLOOD:-blood}" --db "$base/client-db" test wallet-rpc --engine vm --timeout 180
"${BLOOD:-blood}" --db "$base/client-db" test wallet-rpc --engine native --release --timeout 180
"${BLOOD:-blood}" --db "$base/client-db" build kaspa.wallet_rpc.main --release -o "$base/blood-wallet-rpc-watch"
outer="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$here/smoke.py" "$base/native-node" "$base/blood-wallet-rpc-watch" "$outer" "$base" "$here/fixture-manifest.json"

# External compile-only probes; no arbitrary transport/issuer code is run.
mkdir probe
cat > probe/package.blood <<'EOF2'
Package{name:"wallet_rpc_external_probe",src:".",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio,.Env],
 deps:[Dep{name:"kaspa_wallet_rpc_readonly",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio,.Env]}]}
EOF2
sed -i 's/"wallet-rpc"\]/"wallet-rpc","probe"]/' workspace.blood
probe_one(){
 local name="$1" code="$2"
 printf 'namespace wallet_rpc_external\n%s\n' "$code" > probe/attempt.blood
 if "${BLOOD:-blood}" --db "$base/client-db" check probe > attempt.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' attempt.log >/dev/null || ! grep -F 'probe/attempt.blood' attempt.log >/dev/null;then cat attempt.log;exit 1;fi
 echo "$name: refused";cat attempt.log
}
probe_one private_transport 'pub fn attempt(){let _=kaspa.wallet_rpc.channel(80)}'
probe_one private_field_selector 'pub fn attempt()->u64{kaspa.wallet_rpc.request_field(.Info)}'
probe_one opaque_status_field 'pub fn attempt(s:kaspa.wallet_rpc.Status)->u64{s.daa}'
echo 'All 3 external observation helper probes refused compilation.'
if [[ "${KEEP_WALLET_RPC_WORKSPACE:-0}" == 1 ]];then echo "Retained native client at $base/blood-wallet-rpc-watch";fi

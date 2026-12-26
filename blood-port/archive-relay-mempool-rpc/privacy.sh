#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d mempool -a ! -e rpcprobe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood; rm -rf rpcprobe rpcprobe.log' EXIT
mkdir rpcprobe
cat > rpcprobe/package.blood <<'PKG'
Package{name:"external_archive_rpc_probe",src:".",caps:[.Clock,.Env,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio],deps:[Dep{name:"kaspa_mempool_validation",caps:[.Clock,.Env,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio]}]}
PKG
sed -i 's/members:\[/members:["rpcprobe",/' workspace.blood
probe_one(){
 local name="$1" code="$2"
 printf 'namespace external_archive_rpc_probe\n%s\n' "$code" > rpcprobe/attempt.blood
 if "${BLOOD:-blood}" check rpcprobe > rpcprobe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' rpcprobe.log >/dev/null || ! grep -F 'rpcprobe/attempt.blood' rpcprobe.log >/dev/null;then cat rpcprobe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one private_snapshot_pool 'pub fn attempt(s:kaspa.mempool_validation.RelayRpcSnapshot)->kaspa.mempool_validation.Pool{s.pool.clone()}'
probe_one private_snapshot_root 'pub fn attempt(s:kaspa.mempool_validation.RelayRpcSnapshot)->Vec<u8>{s.root.clone()}'
probe_one private_snapshot_generation 'pub fn attempt(s:kaspa.mempool_validation.RelayRpcSnapshot)->Vec<u8>{s.generation.clone()}'
echo "3/3 external archive RPC sealed snapshot probes refused compilation"

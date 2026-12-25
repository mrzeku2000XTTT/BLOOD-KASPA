#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)";p="$here/.."
base="$(mktemp -d "${TMPDIR:-/tmp}/blood-mining-rpc.XXXXXX")"
trap 'if [[ "${KEEP_WORKSPACE:-0}" != 1 ]];then rm -rf -- "$base";fi' EXIT
mkdir -p "$base/tmp" "$base/archive" "$base/live"
export TMPDIR="$base/tmp" BLOOD_PKG_CACHE="$base/pkg-cache" BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
PROTOC="${PROTOC:-$(command -v protoc || command -v vtkprotoc-pv5.13)}"
python3 "$here/generate.py" --check --protoc "$PROTOC"
python3 "$here/stage.py" --stage "$base/ws"
cd "$base/ws"
"${BLOOD:-blood}" check
"${BLOOD:-blood}" lint mining-rpc
"${BLOOD:-blood}" lint dual
"${BLOOD:-blood}" test mining-rpc --engine vm --timeout 180
"${BLOOD:-blood}" test mining-rpc --engine native --release --timeout 300
"${BLOOD:-blood}" build kaspa.tn10_native_node.main --release -o "$base/blood-mining-refusal-node"
# Separate archival proof source and offline executable, never linked to the
# current RPC listener. It accepts no user miner data, nonce, or time.
TMPDIR="$base/archive" python3 "$here/stage_archive_cli.py" | tee "$base/archive-stage.log"
archive="$(sed -n 's/^Archive CLI source-only workspace: //p' "$base/archive-stage.log")"
[[ "$archive" == "$base/archive"/blood-continuous-advance.* && -d "$archive" ]]
(cd "$archive"; "${BLOOD:-blood}" check archive-cli; "${BLOOD:-blood}" lint archive-cli; "${BLOOD:-blood}" build kaspa.archive_template_cli.main --release -o "$base/blood-archive-template-review")
mkdir probe
cat >probe/package.blood <<'EOF2'
Package{name:"mining_rpc_external_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_mining_rpc_refusal",caps:[.Fs]}]}
EOF2
sed -i 's/\], toolchain:/,"probe"], toolchain:/' workspace.blood
probe_one(){
 local name="$1" code="$2"
 printf 'namespace mining_rpc_external\n%s\n' "$code" >probe/probe.blood
 if "${BLOOD:-blood}" check >probe-result.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' probe-result.log >/dev/null || ! grep -F 'probe/probe.blood' probe-result.log >/dev/null;then cat probe-result.log;exit 1;fi
 echo "$name: refused";cat probe-result.log
}
probe_one gate_forgery 'pub fn attempt()->kaspa.mining_rpc.Gate{kaspa.mining_rpc.Gate{phase:.GenesisOnly,epoch:1,marker:[],generation:.None}}'
probe_one gate_read 'pub fn attempt(g:kaspa.mining_rpc.Gate)->u64{g.epoch}'
probe_one private_wire 'pub fn attempt()->Vec<u8>{kaspa.mining_rpc.refusal_wire(1,"fake")}'
echo 'All 3 external privacy probes refused compilation.'
outer="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 "$here/verify_live.py" "$base/blood-mining-refusal-node" "$base/blood-archive-template-review" "$outer" "$base/live" "$PROTOC"

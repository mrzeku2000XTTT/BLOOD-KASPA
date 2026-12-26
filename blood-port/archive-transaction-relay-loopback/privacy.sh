#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d mempool -a ! -e relayprobe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood; rm -rf relayprobe relayprobe.log' EXIT
mkdir relayprobe
cat > relayprobe/package.blood <<'PKG'
Package{name:"external_archive_relay_probe",src:".",caps:[.Clock,.Env,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio],deps:[Dep{name:"kaspa_mempool_validation",caps:[.Clock,.Env,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio]}]}
PKG
sed -i 's/members:\[/members:["relayprobe",/' workspace.blood
probe_one(){
 local name="$1" code="$2"
 printf 'namespace external_archive_relay_probe\n%s\n' "$code" > relayprobe/attempt.blood
 if "${BLOOD:-blood}" check relayprobe > relayprobe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' relayprobe.log >/dev/null || ! grep -F 'relayprobe/attempt.blood' relayprobe.log >/dev/null;then cat relayprobe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one sealed_row 'pub fn attempt(s:kaspa.mempool_validation.ArchiveRelay)->u64{s.row}'
probe_one private_raw_reply 'pub fn attempt(){let _=kaspa.mempool_validation.encode_relay_notfound([0u8;32])}'
echo "2/2 external relay authority/private helper probes refused compilation"

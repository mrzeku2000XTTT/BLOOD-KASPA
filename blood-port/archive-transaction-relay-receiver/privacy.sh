#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d mempool -a ! -e receiveprobe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood; rm -rf receiveprobe receiveprobe.log' EXIT
mkdir receiveprobe
cat > receiveprobe/package.blood <<'PKG'
Package{name:"external_archive_receive_probe",src:".",caps:[.Clock,.Env,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio],deps:[Dep{name:"kaspa_mempool_validation",caps:[.Clock,.Env,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio]}]}
PKG
sed -i 's/members:\[/members:["receiveprobe",/' workspace.blood
probe_one(){
 local name="$1" code="$2"
 printf 'namespace external_archive_receive_probe\n%s\n' "$code" > receiveprobe/attempt.blood
 if "${BLOOD:-blood}" check receiveprobe > receiveprobe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' receiveprobe.log >/dev/null || ! grep -F 'receiveprobe/attempt.blood' receiveprobe.log >/dev/null;then cat receiveprobe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one sealed_batch_progress 'pub fn attempt(s:kaspa.mempool_validation.ArchiveReceiveBatch)->u64{s.next}'
probe_one sealed_transition_event 'pub fn attempt(s:kaspa.mempool_validation.ReceiveTransition)->kaspa.mempool_validation.ReceiveEvent{s.event.clone()}'
probe_one private_issuer 'pub fn attempt(s:kaspa.mempool_validation.ArchiveMemSession){let _=kaspa.mempool_validation.no_receive(s,[0u8;32],.None,.PeerNotFound)}'
echo "3/3 external receive authority/private helper probes refused compilation"

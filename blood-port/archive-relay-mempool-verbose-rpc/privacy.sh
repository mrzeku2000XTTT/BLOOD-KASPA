#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d rpc-tx -a ! -e verboseprobe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood; rm -rf verboseprobe verboseprobe.log' EXIT
mkdir verboseprobe
cat > verboseprobe/package.blood <<'PKG'
Package{name:"external_archive_verbose_probe",src:".",caps:[.Clock,.Env,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio],deps:[Dep{name:"kaspa_rpc_transaction_admission",caps:[.Clock,.Env,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio]}]}
PKG
sed -i 's/members:\[/members:["verboseprobe",/' workspace.blood
probe_one(){
 local name="$1" code="$2"
 printf 'namespace external_archive_verbose_probe\n%s\n' "$code" > verboseprobe/attempt.blood
 if "${BLOOD:-blood}" check verboseprobe > verboseprobe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' verboseprobe.log >/dev/null || ! grep -F 'verboseprobe/attempt.blood' verboseprobe.log >/dev/null;then cat verboseprobe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one private_arbitrary_mass 'pub fn attempt(d:kaspa.rpc_transaction_admission.Draft){let _=kaspa.rpc_transaction_admission.encode_rpc_wire_mode(d,.Some(0))}'
probe_one private_transaction_verbose 'pub fn attempt(d:kaspa.rpc_transaction_admission.Draft){let _=kaspa.rpc_transaction_admission.verbose_transaction(d,0)}'
echo "2/2 external arbitrary-mass/private verbose helpers refused compilation"

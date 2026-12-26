#!/usr/bin/env bash
set -euo pipefail
cd "$1";[[ ! -e probe ]];mkdir probe;cp workspace.blood workspace.before-privacy
trap 'mv workspace.before-privacy workspace.blood;rm -rf probe probe-result.log' EXIT
sed -Ei 's/\], *toolchain:/,"probe"],toolchain:/' workspace.blood
grep -F '"probe"]' workspace.blood >/dev/null
cat >probe/package.blood <<'BLOOD'
Package{name:"wallet_hd_public_external_probe",src:".",caps:[.Env,.Stdio],deps:[Dep{name:"kaspa_wallet_hd_public",caps:[.Env,.Stdio]}]}
BLOOD
printf 'namespace wallet_hd_public_external\npub fn attempt(k:kaspa.wallet_hd_public.ExtendedPub)->u32{kaspa.wallet_hd_public.inspect(k).child_number}\n' >probe/probe.blood
"${BLOOD:-blood}" check probe;echo "Public dependency control compiled."
probe_one(){
 local name="$1" code="$2"
 printf 'namespace wallet_hd_public_external\n%s\n' "$code" >probe/probe.blood
 if "${BLOOD:-blood}" check probe >probe-result.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei 'rejected (unbound_name|unbound_field|privacy_violation|sealed_field_read|sealed_field_write|sealed_field_construct|sealed[^: ]*|private[^: ]*|visibility[^: ]*)' probe-result.log >/dev/null || ! grep -F 'probe/probe.blood' probe-result.log >/dev/null;then cat probe-result.log;exit 1;fi
 echo "$name: refused";cat probe-result.log
}
probe_one public_value_forge 'pub fn attempt()->kaspa.wallet_hd_public.ExtendedPub{kaspa.wallet_hd_public.ExtendedPub{version:.Kpub,depth:0,parent:[0u8;4],child:0,chain:[0u8;32],key:[0u8;33]}}'
probe_one sealed_key_field 'pub fn attempt(k:kaspa.wallet_hd_public.ExtendedPub)->[u8;33]{k.key}'
probe_one private_tweak 'pub fn attempt() fails {std.DivByZero}{let _=kaspa.wallet_hd_public.tweak([0u8;33],[0u8;32])?}'
probe_one private_math 'pub fn attempt(){let _=kaspa.wallet_hd_public.generator()}'
echo "All 4 external privacy probes refused compilation."

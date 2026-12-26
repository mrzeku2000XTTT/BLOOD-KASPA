# Verification

- Blood 0.0.22 actual native release executable SHA256 4d4554c73eb040ee93909b4fa52f2fc47e1e3fb4961886bac394adac50367a46.
- Exact 240 staged files ledger 0d24a6643cf02f23aae9d2e899460ba4338ade6f68dab43d90257d64f1214825. Previous frozen native bundle source c2e7b6871dd8a2e9323eeae441cfb2a76c4303c767420568cce151754d2f6a3f; prior staged ledger 133a366ef4dad67dfe6ee3ca096bd86f404f69fbe7593a92dff2f85b4bbe1349. Actual build stage and final exact stage matched all 240 files byte-for-byte.
- Compiler: ok: check; ok: 0 lint findings; pure codec controls VM picked=2 executed=2 passed=2 failed=0 skipped=0 refused=0; same native release 2/2. External compiler denial probes: private Anchor issuer (privacy_violation), sealed active flag and Plan bytes (sealed_field_read), private activate and stage_plan helpers (unbound_name).
- Actual same-stream capture SHA 67438b50d44892e614fa4be9e4dbf049041e890e49cc915f377f6c1df66aa1a5. Independent oracle 317 exact recorded envelopes and full original stage wire; oracle.json SHA 8c66b4d5f2bab0c0f958fe8b38e83bfcc0f1b6babb76444cccec9a320daa2a03. Actual native VERIFICATION.json SHA 6218aad6f4f31335ccb3427001b9c61abad1937647e73e25efcc1186b8413983; PASS native durable archival proof/trusted/UTXO intake: 36 checks; two actual SIGKILLs; 10 exact final files.
- Independently expected and native exact immutable manifest revisions:

| Rev | Phase | Exact SHA256 |
|---:|---:|---|
|0|0 source anchor only|be31e324549e39e5a460a6a11374a79b2c75419763145b6d1e4f1d24709106f5|
|1|1 compact proof|84e4eb641a7c5fe4bf9e05ce35c184bc4dedb14bd5b1f81e4182a2789552f8b4|
|2|2 trusted complete|952a5473b206f353e5d9788c0981719c63c311e83bf037805fa04259d14645e0|
|3|3 original UTXO complete|0ed618585c7ea575034347c8fb74154d94bfd8d4958fe08e60f091da399aec1d|
|4|2 rollback|d64e7a61bc032cca63ecc5d3fe815f9d8177583661ae89c98788ad9dfdd17fe4|
|5|3 exact reuse|3150e05ec5914c7b717f3d4b33426af489ed8ab78b26f78668b6c6e3e36100c7|

Each native status report and disk object matched independently generated full-byte expectations. All 10 final files exact. This is original public skip-PoW archive evidence, not current proof/trusted/UTXO admission or active state.

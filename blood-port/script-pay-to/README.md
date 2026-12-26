# Script pay-to templates

Pinned Rusty Kaspa v2.3.0 `pay_to_pub_key`, `pay_to_pub_key_ecdsa`, and
`pay_to_script_hash` in `crypto/txscript/src/standard.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`pay_to_pub_key_script` accepts only length 32. The bytes are `0x20`,
then the 32 payload bytes, then `0xac`. The result length is 34. Length
31 and length 33 are none.

`pay_to_pub_key_ecdsa_script` accepts only length 33. The bytes are
`0x21`, then the 33 payload bytes, then `0xab`. The result length is 35.
Length 32 and length 34 are none.

`pay_to_script_hash_script` accepts only length 32. The bytes are `0xaa`,
then `0x20`, then the 32 hash bytes, then `0x87`. The result length is
35. It does not hash the redeem script. Length 31 and length 33 are none.

These functions do not hash and do not build an address. A wrong payload
length returns none. Empty input is none for all three. This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Pins

| Input | Result |
| --- | --- |
| 32 bytes of `0x11` | `0x20`, then 32 bytes of `0x11`, then `0xac` |
| 33 bytes of `0x22` | `0x21`, then 33 bytes of `0x22`, then `0xab` |
| 32 bytes of `0x33` | `0xaa 0x20`, then 32 bytes of `0x33`, then `0x87` |
| empty, for all three | none |
| pub key length 31 or 33 | none |
| ecdsa length 32 or 34 | none |
| script hash length 31 or 33 | none |

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

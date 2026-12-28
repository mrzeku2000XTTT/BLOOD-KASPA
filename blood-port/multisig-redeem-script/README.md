# Multisig redeem scripts

Pinned Rusty Kaspa v2.3.0 `multisig_redeem_script` and
`multisig_redeem_script_ecdsa` in `crypto/txscript/src/standard/multisig.rs`
at `2607c4629fe3eddad4e957247c6955358fc96e04`.

Schnorr keys are 32 bytes. The script is the required count, each key
pushed with prefix `0x20`, the key count, then opcode `0xae`. ECDSA keys
are 33 bytes and use prefix `0x21` and opcode `0xa9`. Counts 0 through
16 are one opcode: 0 is `0x00` and 1 through 16 are `0x50` plus the
count. Counts 17 and 21 are `01 11` and `01 15`.

Status 1 means required is above the key count, including an empty list
with required 1. Status 2 means the key list is empty and required is 0.
Status 3 means the byte length is not a whole number of keys. Status 4
means the script would pass 1000000 bytes. The pinned function does not
apply the separate public cap of 20 keys, so 21 keys are status 0.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

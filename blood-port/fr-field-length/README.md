# Fr field length

Pinned Rusty Kaspa v2.3.0 Fr byte-length gate in
`crypto/txscript/src/zk_precompiles/fields/mod.rs`
`TryFrom` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`FR_BYTES` is 32. Any other length is rejected before field decoding.
Length 32 returns 0. Length 0 returns 1. Length 16 returns 1. Length 31
returns 1. Length 33 returns 1. Length 64 returns 1. Length
18446744073709551615 returns 1.

This does not decode a field element and does not verify a proof.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

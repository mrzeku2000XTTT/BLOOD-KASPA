# Hash opcode key length

Pinned Rusty Kaspa v2.3.0 key gates in
`crypto/txscript/src/opcodes/mod.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`OpBlake2bWithKey` is `0xa7`. `blake2b_key_fits` is true when the key
length is at most `blake2b_simd::KEYBYTES`, which is 64. Length 64 fits.
Length 65 does not.

`OpBlake3WithKey` is `0xda`. `blake3_key_fits` is true only when the key
length is exactly `blake3::KEY_LEN`, which is 32. Length 31 and length
33 do not fit.

These functions do not hash the bytes. This is not a script engine and
not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

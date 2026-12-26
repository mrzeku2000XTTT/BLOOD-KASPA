# Script public key Borsh bytes

Pinned Rusty Kaspa v2.3.0 `ScriptPublicKey` Borsh layout in
`consensus/core/src/tx/script_public_key.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

The version is a little-endian `u16`. The script follows as a little-endian
`u32` length and then that many bytes. Version 12 and twenty bytes of 32
start with `0c 00 14 00 00 00`. Version 55455 and two hundred bytes of 11
start with `9f d8 c8 00 00 00`. An empty script is six zero bytes. A body
shorter than 6 bytes, a length that overruns the body, or a length that leaves
trailing bytes is none.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

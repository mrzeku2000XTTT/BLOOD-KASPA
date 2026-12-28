# Explicit push encoded size

Pinned Rusty Kaspa v2.3.0 `ScriptBuilder::explicit_push_encoded_size` in
`crypto/txscript/src/script_builder.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`explicit_push_size` counts the bytes of the explicit push form for a
payload length. It does not build the push bytes. It does not
canonicalize a single byte into Op1Negate or Op1 through Op16.

Length 0 through 75 returns length + 1. Length 76 through 255 returns
length + 2. Length 256 through 65535 returns length + 3. A longer
length returns length + 5.

Length 1 returns 2. The canonical encoding of the byte `0x01` is one byte, and this function does not use that form.

Pins: 0 is 1; 1 is 2; 75 is 76; 76 is 78; 255 is 257; 256 is 259;
65535 is 65538; 65536 is 65541.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

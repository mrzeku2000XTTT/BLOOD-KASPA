# Lock-time script push

Pinned Rusty Kaspa v2.3.0 `ScriptBuilder::add_u64` in
`crypto/txscript/src/script_builder.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`add_lock_time` and `add_sequence` both call it.

`lock_time_script` writes the value as 8 little-endian bytes, then drops
the high zero bytes. Zero stays an empty payload. It pushes that payload
with the canonical rules. Empty is `0x00`. A single byte `0x81` is `0x4f`.
A single byte from 1 through 16 is `0x50` plus that byte. Any other payload
of 1 through 8 bytes starts with an opcode equal to its length and then
the bytes. A fresh builder never hits the script-size limit for these
values. It does not append a sign byte.

Pins: 0 is 00; 1 is 51; 16 is 60; 17 is 0111; 129 is 4f; 128 is 0180;
255 is 01ff; 256 is 020001; 9223372036854775808 is 080000000000000080.

128 trims to the byte `0x80` and is `0180`, not the signed form `028000`.
255 trims to the byte `0xff` and is `01ff`, not the signed form `02ff00`.
Upstream `test_u64` expects `0xff` as OpData1 followed by `0xff`.

This is not a signer and not the explicit size counter.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

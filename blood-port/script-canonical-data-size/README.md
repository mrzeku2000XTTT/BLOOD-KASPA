# Canonical data size

Pinned Rusty Kaspa v2.3.0 `ScriptBuilder::canonical_data_size` in
`crypto/txscript/src/script_builder.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`canonical_data_size` counts the bytes of the canonical data encoding.
It does not build the push bytes. Empty data returns 1. A single byte
from 1 through 16 returns 1. A single byte `0x81` returns 1. Every other
payload uses the explicit size.

Length 0 through 75 would add 1, but empty is already handled. A single
byte outside that special set has length 1 and returns 2. Length 2
through 75 returns length + 1. Length 76 through 255 returns length + 2.
Length 256 through 65535 returns length + 3. A longer payload returns
length + 5.

The byte `0x00` has size 2. The byte `0x01` has size 1, while
`explicit_push_size(1)` is 2.

Pins: empty is 1; 01 is 1; 10 is 1; 81 is 1; 00 is 2; 11 is 2; 80 is 2; two bytes 0000 are 3; 75 bytes are 76; 76 bytes are 78; 255 bytes are 257; 256 bytes are 259; 65535 bytes are 65538; 65536 bytes are 65541.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

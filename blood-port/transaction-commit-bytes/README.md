# Transaction commit bytes

Pinned Rusty Kaspa v2.3.0 `ComputeCommit` Borsh bytes in
`consensus/core/src/tx.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`.

Version 0 uses tag 0 and one count byte. Value 256 is none. Value 0 is bytes
`00 00`. Value 7 is bytes `00 07`. The reader accepts exactly those two bytes
and returns the second byte.

Every version greater than or equal to 1 uses tag 1 and a little-endian u16
budget. Value 65536 is none. Value 0 is bytes `01 00 00`. Value 256 is bytes
`01 00 01`. Value 65535 is bytes `01 ff ff`. Version 65535 value 1 is bytes
`01 01 00`.

A one-byte body is none. A version 0 body that starts with 1 is none. A
version 1 body that starts with 0 is none.

This encodes only the commit suffix. It does not encode an input.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

# Transaction output Borsh bytes

Pinned Rusty Kaspa v2.3.0 `TransactionOutput` Borsh layout in
`consensus/core/src/tx.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

The value is a little-endian `u64`. The script public key follows as a
little-endian `u16` version, a little-endian `u32` script length, and the
script bytes. An option tag comes last. Tag 0 has no covenant. Tag 1 is
followed by a little-endian `u16` index and a 32-byte id. An empty output is
15 zero bytes. Index 256 starts `00 01`. A script longer than 4294967295
bytes is none. Tag 2 is none.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

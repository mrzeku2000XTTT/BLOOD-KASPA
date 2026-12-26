# Transaction input Borsh bytes

Pinned Rusty Kaspa v2.3.0 `TransactionInput` Borsh layout in
`consensus/core/src/tx.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

The id is 32 bytes. The index is a little-endian `u32`. The script is a
little-endian `u32` length and then that many bytes. The sequence is a
little-endian `u64`. A commit tag follows. Tag 0 is one count byte. Tag 1 is
a little-endian `u16` budget. An empty input is 50 zero bytes. Index 256
starts `00 01` at offset 32. Tag 2 is none.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

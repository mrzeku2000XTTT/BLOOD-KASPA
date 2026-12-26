# Transaction bytes

Pinned Rusty Kaspa v2.3.0 `Transaction` Borsh frame in
`consensus/core/src/tx.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`.

This writes the outer frame only. It does not parse an input body, an output
body, or the tail.

Field order is a little-endian u16 version, a little-endian u32 input count,
the input bytes unchanged, a little-endian u32 output count, the output bytes
unchanged, and the tail bytes unchanged.

An empty frame with an 80-byte zero tail is 90 zero bytes. Version 1 makes
the first two bytes `01 00`. Input count 256 with an empty input blob writes
`00 01 00 00` at offset 2. One 50-byte input, count 1, no outputs, and an
80-byte zero tail has length 140, and bytes 2 through 5 are `01 00 00 00`.

`transaction_bytes` returns none when `input_count` or `output_count` is above
4294967295. `transaction_version` and `transaction_input_count` return none
when the encoded length is below 6. They read the first two bytes as a
little-endian u16 and the next four bytes as a little-endian u32. It does not
hash the id and it does not build a transaction.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

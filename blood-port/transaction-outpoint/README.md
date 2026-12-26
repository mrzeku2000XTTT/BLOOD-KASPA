# Transaction outpoint

Pinned Rusty Kaspa v2.3.0 `TransactionOutpoint` in `consensus/core/src/tx.rs`
at `2607c4629fe3eddad4e957247c6955358fc96e04`.

Canonical bytes are the 32-byte transaction id followed by the u32 index in
little-endian. The total length is 36. `outpoint_bytes` returns none unless
the id length is 32. `outpoint_id` returns the first 32 bytes.
`outpoint_index` reads bytes 32 through 35 as a little-endian u32. Both
readers return none unless the encoded length is 36.

The empty outpoint is 36 zero bytes and its index is 0. The max outpoint is
36 bytes of `0xff` and its index is 4294967295. The first sample id in that
Rust file is `165e38e8b3914595d9c641f3b8eec2f34611896b821a683b7a4edefe2c000000`
with index 4294967290. Those four index bytes are `fa ff ff ff`. Index 1
ends in `01 00 00 00`. Index 256 ends in `00 01 00 00`. Lengths 31 and 33
are rejected for the id. Lengths 35 and 37 are rejected for the readers.

This does not hash the id, look up an entry, or build a transaction.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

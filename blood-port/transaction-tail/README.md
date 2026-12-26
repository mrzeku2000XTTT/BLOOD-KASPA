# Transaction tail

Pinned Rusty Kaspa v2.3.0 `Transaction` fields after the output vector in
`consensus/core/src/tx.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`.

Field order is a little-endian u64 lock time, exactly 20 subnetwork bytes, a
little-endian u64 gas, a little-endian u32 payload length, the payload bytes,
a little-endian u64 mass, and exactly 32 cached id bytes.

An empty tail is 80 zero bytes. A payload of one byte `0xab` has length 81.
Bytes 36 through 39 are `01 00 00 00`, and byte 40 is `0xab`. Twenty bytes of
`0x11` are the subnetwork and start at offset 8.

`transaction_tail_bytes` returns none unless the subnetwork length is 20, the
cached id length is 32, and the payload length is at most 4294967295.
Subnetwork lengths 19 and 21 are none. Cached id lengths 31 and 33 are none.
Readers return none unless the encoded length is exactly 80 plus the payload
length. It does not hash the id and it does not build a transaction.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

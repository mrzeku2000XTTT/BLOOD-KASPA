# Covenant binding bytes

Pinned Rusty Kaspa v2.3.0 `CovenantBinding` in
`consensus/core/src/tx.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

Borsh field order is the u16 input index in little-endian, then the 32-byte
id. The total length is 34.

`covenant_binding_bytes` returns none unless the id length is 32. The result
is the two little-endian index bytes followed by those 32 bytes.
`covenant_binding_index` and `covenant_binding_id` return none unless the
encoded length is 34. The index reader reads bytes 0 and 1 as a little-endian
u16. The id reader returns bytes 2 through 33.

Index 0 and 32 zero bytes is 34 zero bytes. Index 1 and 32 bytes of `0x11`
starts with `01 00`. Index 256 starts with `00 01`. Index 65535 starts with
`ff ff`. Id lengths 31 and 33 are none. Encoded lengths 33 and 35 are none.

This does not hash the id and it does not build a transaction.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

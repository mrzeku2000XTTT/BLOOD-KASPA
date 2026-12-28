# Genesis covenant group bytes

Pinned Rusty Kaspa v2.3.0 `GenesisCovenantGroup` in
`consensus/core/src/tx.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

Borsh field order is the u16 authorizing input in little-endian, then a
little-endian u32 output count, then each little-endian u32 output index.

`genesis_covenant_group_bytes` returns none when an output index does not fit
in a u32. An empty output list is six zero bytes. One output index makes ten
bytes. Authorizing input 1 and output `0x11` starts with `01 00`. Authorizing
input 256 starts with `00 01`. Authorizing input 65535 starts with `ff ff`.
Output 256 is `00 01 00 00`. Output 4294967295 is `ff ff ff ff`. Output
4294967296 is none.

`genesis_covenant_group_authorizing_input` and
`genesis_covenant_group_outputs` return none unless the encoded length is
`6 + 4 * count`. Lengths 0, 5, 7, and 9 are none. A count that does not fill
the buffer is none.

This does not hash the covenant id and it does not build a transaction. It
does not check output order.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

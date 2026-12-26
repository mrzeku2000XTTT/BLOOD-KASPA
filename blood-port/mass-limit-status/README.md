# Block mass limit status

Pinned Rusty Kaspa v2.3.0 mainnet block mass limits in
`consensus/core/src/config/params.rs` `MAINNET_PARAMS` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

Compute is 500000. Storage is 500000. Transient is 1000000.

`mass_limit_status` compares caller-supplied totals with caller-supplied
limits. It returns 1 when compute is greater than its limit. Else it returns
2 when storage is greater than its limit. Else it returns 3 when transient is
greater than its limit. Else it returns 0. A total equal to its limit is 0.

`0,0,0,0,0,0` is 0. `500000,500000,1000000,500000,500000,1000000` is 0.
`500001,0,0,500000,500000,1000000` is 1.
`500000,500001,0,500000,500000,1000000` is 2.
`500000,500000,1000001,500000,500000,1000000` is 3.
`500001,500001,1000001,500000,500000,1000000` is 1.
`18446744073709551615,0,0,18446744073709551615,1,1` is 0.
`0,1,0,0,0,0` is 2.

This does not compute a mass and does not admit a block.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

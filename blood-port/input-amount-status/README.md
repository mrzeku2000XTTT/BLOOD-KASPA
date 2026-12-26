# Input amount status

Pinned Rusty Kaspa v2.3.0 input amount total in
`consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs`
at `2607c4629fe3eddad4e957247c6955358fc96e04`.

An empty list is 0. A zero amount is 0. Amounts 100 and 50 are 0.
The total may reach 2900000000000000000.
One sompi above that is 2. The u64 maximum alone is 2.
Amount 1 followed by 18446744073709551615 is 1.

This reports a sum status. It does not subtract outputs.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

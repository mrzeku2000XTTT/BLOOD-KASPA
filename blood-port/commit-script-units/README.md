# Commit script units

Pinned Rusty Kaspa v2.3.0 `ComputeBudget` and `SigopCount` prices in
`consensus/core/src/mass/units.rs` and `ComputeCommit::allowed_script_units`
in `consensus/core/src/tx.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`.

The free allowance is 9999. Budget 0 allows 9999 script units. Budget 1
allows 19999. Budget 10 allows 109999. Budget 11 allows 119999. Budget 12
allows 129999. Budget 65535 allows 655359999.

A budget unit is 100 grams and 10000 script units. Budget 1 is 100 grams.
Budget 65535 is 6553500 grams and 655350000 script units.

A count unit is 1000 grams and 100000 script units. Count 0 allows 9999.
Count 1 is 1000 grams, 100000 script units, and allows 109999. Count 255 is
255000 grams, 25500000 script units, and allows 25509999.

This prices one commit value. It does not encode a transaction.
It does not choose a version.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

# Commit unit total

Pinned Rusty Kaspa v2.3.0 summed compute-commit units in
`consensus/core/src/mass/mod.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`.

Version 0 sums counts. Each count is at most 255. Counts 255 and 255 sum to
510. Counts 255 and 1 sum to 256. A count of 256 is none.

Version 1 and every greater version sums budgets. Each budget is at most
65535. Budgets 65535 and 1 sum to 65536. A budget of 65536 is none. Version
65535 uses that same budget cap.

This adds commit units. It does not price grams.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

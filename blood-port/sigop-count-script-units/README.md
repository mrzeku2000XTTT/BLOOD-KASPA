# Sigop count script units

Pinned Rusty Kaspa v2.3.0 `SigopCount` script units in
`consensus/core/src/mass/units.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`SCRIPT_UNITS_PER_SIGOP_COUNT_UNIT` is 100000.

`sigop_count_script_units` takes a u8 count and returns that count as u64
times 100000. Count 0 is 0. Count 1 is 100000. Count 2 is 200000. Count 255
is 25500000.

This does not add the free allowance 9999. This does not convert grams into
mass.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

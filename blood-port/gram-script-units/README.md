# Gram script units

Pinned Rusty Kaspa v2.3.0 conversion from `Gram` to `ScriptUnits` in
`consensus/core/src/mass/units.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`.

One gram is 100 script units. Zero grams is 0. One gram is 100. One hundred
grams is 10000. One thousand grams is 100000.

The largest accepted gram count is 184467440737095516. That count is
18446744073709551600 script units. A gram count of 184467440737095517 is none.

This converts a gram count. It does not price a budget or a count.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

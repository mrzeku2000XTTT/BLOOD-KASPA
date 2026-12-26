# Script units arithmetic

Pinned Rusty Kaspa v2.3.0 `ScriptUnits::saturating_add`, `ScriptUnits::saturating_sub`, and `ScriptUnits::checked_sub` in `consensus/core/src/mass/units.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`.

`script_units_saturating_add` of 1 and 2 is 3. Adding `18446744073709551615` and 1 stays `18446744073709551615`. Adding `18446744073709551615` and `18446744073709551615` stays `18446744073709551615`.

`script_units_saturating_sub` of 5 and 3 is 2. Subtracting 1 from 0 is 0. Subtracting 5 from 3 is 0.

`script_units_checked_sub` of 5 and 3 is 2. Subtracting 0 from 0 is 0. Subtracting 5 from 3 is none. Subtracting 1 from 0 is none.

The panicking Add and Sub operators are not ported. Gram prices and allowed-unit prices are not computed here.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

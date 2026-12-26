# Script mass total

Pinned Rusty Kaspa v2.3.0 script mass multiply in `MassCalculator::calc_non_contextual_masses` at `consensus/core/src/mass/mod.rs` commit `2607c4629fe3eddad4e957247c6955358fc96e04`.

`script_mass_from_total` prices a summed unit total. Version 0 multiplies that total by 1000. Version 1 and every greater version multiplies that total by 100.

Version 0 and total 0 is 0. Version 0 and total 1 is 1000. Version 0 and total 255 is 255000. Version 0 and total 256 is 256000. Version 0 and total 18446744073709551 is 18446744073709551000. Version 0 and total 18446744073709552 is none.

Version 1 and total 0 is 0. Version 1 and total 1 is 100. Version 1 and total 65535 is 6553500. Version 1 and total 65536 is 6553600. Version 1 and total 184467440737095516 is 18446744073709551600. Version 1 and total 184467440737095517 is none. Version 65535 and total 1 is 100.

This does not convert grams into script units and does not cap one input.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

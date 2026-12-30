# Compute byte mass

Pinned Rusty Kaspa v2.3.0 `compute_mass_for_size` multiply in `MassCalculator::calc_non_contextual_masses` at `consensus/core/src/mass/mod.rs` commit `2607c4629fe3eddad4e957247c6955358fc96e04`.

`compute_byte_mass` multiplies a caller-supplied byte size by `mass_per_byte`. A zero `mass_per_byte` is 0. Zero bytes and mass 1 is 0. One byte and mass 1 is 1. 94 bytes and mass 1 is 94. 10 bytes and mass 10 is 100. The maximum byte size and mass 0 is 0. The maximum byte size and mass 1 is 18446744073709551615. The maximum byte size and mass 2 is none. 4611686018427387903 bytes and mass 4 is 18446744073709551612. 4611686018427387904 bytes and mass 4 is none. 2 bytes and mass 9223372036854775807 is 18446744073709551614. 3 bytes and mass 9223372036854775807 is none.

This does not estimate a transaction and does not apply the transient factor.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

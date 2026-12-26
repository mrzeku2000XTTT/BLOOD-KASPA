# Script public key bytes

Pinned Rusty Kaspa v2.3.0 output fold in `MassCalculator::calc_non_contextual_masses` at `consensus/core/src/mass/mod.rs` commit `2607c4629fe3eddad4e957247c6955358fc96e04`.

`script_public_key_byte_total` adds 2 plus each output script length. An empty list is 0. One script length 0 is 2. Script length 34 is 36. Two script lengths 0 and 0 are 4. Script lengths 34 and 1 are 39. Script length 18446744073709551613 is 18446744073709551615. Script length 18446744073709551614 is none. Script lengths 18446744073709551613 and 0 are none.

This does not multiply by a mass per byte and does not estimate a transaction.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

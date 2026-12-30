# Transient byte mass

Pinned Rusty Kaspa v2.3.0 `TRANSIENT_BYTE_TO_MASS_FACTOR` in `consensus/core/src/constants.rs` and the transient mass multiply in `consensus/core/src/mass/mod.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`. The factor is 4.

`transient_byte_mass` multiplies the caller-supplied byte size by 4. Zero bytes is 0. One byte is 4. 94 bytes is 376. 125000 bytes is 500000. 4611686018427387903 bytes is 18446744073709551612. 4611686018427387904 bytes is none.

This function does not compute a transaction size. Gram prices and allowed-unit prices are not computed here.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

# Compute mass sum

Pinned Rusty Kaspa v2.3.0 non-contextual compute mass sum in
`consensus/core/src/mass/mod.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`.

The sum is the size mass, plus the script public key mass, plus the script
mass. Zero is 0. Masses 1, 2, and 3 sum to 6. Masses 10, 20, and 100 sum to
130.

The maximum mass alone is 18446744073709551615. One more on any term is none.
Masses 1, 18446744073709551613, and 1 sum to 18446744073709551615. Masses 1,
18446744073709551614, and 1 are none.

This adds three masses. It does not multiply a byte size.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

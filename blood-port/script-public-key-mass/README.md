# Script public key mass

Pinned Rusty Kaspa v2.3.0 script public key mass bytes in
`consensus/core/src/mass/mod.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`.

The byte count is 2 plus the script length, then times the mass per byte.
An empty script at mass 10 is 20. Mass 0 is 0. Script length 34 at mass 10
is 360. Script length 1 at mass 1 is 3.

Script length 18446744073709551613 at mass 1 is 18446744073709551615.
Script length 18446744073709551614 is none. An empty script at mass
18446744073709551615 is none. An empty script at mass 9223372036854775807
is 18446744073709551614. Script length 1 at that mass is none.

This prices one script public key. It does not estimate a transaction.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

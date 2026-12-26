# Standard script public key excess units

Pinned Rusty Kaspa v2.3.0 standard script public key excess charge in
`crypto/txscript/src/lib.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`STANDARD_SCRIPT_PUB_KEY_MAX_SIZE` is 35.

`standard_spk_excess_units` takes a script length and returns the excess
grams as script units. Excess grams are the length minus 35, or zero when
the length is not larger. One gram is 100 script units. The multiply is
checked.

Lengths 0 through 35 are 0. Length 36 is 100. Length 100 is 6500. Length
1000000 is 99996500. Length 184467440737095551 is 18446744073709551600.
Length 184467440737095552 is none. The u64 maximum 18446744073709551615
is none.

This is a checked multiply. It does not add 9999. It does not price a whole
script mass.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

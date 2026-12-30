# Transaction estimated parts

Pinned Rusty Kaspa v2.3.0 `transaction_input_estimated_serialized_size` and
`transaction_output_estimated_serialized_size` in
`consensus/core/src/mass/mod.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`.

An input is 36, plus 8, plus the script length, plus 8. Version 0 does not add
2 and does not add a count byte. Empty script version 0 is 52. Script length 1
version 0 is 53. Version 1 or greater adds 2. Empty script version 1 is 54.
Script length 3 version 1 is 57. Empty script version 65535 is 54.

An output is 8, plus 2, plus 8, plus the script length. A covenant adds 34.
Empty script and no covenant is 18. Script length 20 and no covenant is 38.
Empty script with a covenant is 52. Script length 1 with a covenant is 53.

This is only the input and output parts. It is not the full transaction estimate. Empty version 0 totaling 94 is not computed here.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

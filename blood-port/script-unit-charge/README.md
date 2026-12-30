# Script unit charge

Pinned Rusty Kaspa v2.3.0 script unit charge in
`crypto/txscript/src/runtime_resource_meter.rs`
at `2607c4629fe3eddad4e957247c6955358fc96e04`.

A limit of 250 and a charge of 200 leaves 50 and reports 200 used.
A later charge of 100 does not fit. The remaining count stays 50 and the reported used count is 300.
A limit of 100 and a charge of 60 leaves 40.
A charge of 18446744073709551615 against 40 remaining reports that same maximum.
A charge of 0 leaves the remaining count unchanged.
A charge equal to the remaining count leaves 0.
A remaining count above the limit is not a fit.

This reports one charge. It does not run a script.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

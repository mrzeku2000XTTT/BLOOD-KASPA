# Sigop unit charge

Pinned Rusty Kaspa v2.3.0 sigop unit charge in
`crypto/txscript/src/runtime_resource_meter.rs`
at `2607c4629fe3eddad4e957247c6955358fc96e04`.

A limit of 250, a unit price of 100, and a count of 2 leaves 50, reports 200 used, and advances the count to 2.
A later count of 1 does not fit. The remaining count stays 50, the reported used count is 300, and the op count stays 2.
A zero price charges nothing. The op count still advances, and it stops at 65535.
A count of 65534 plus 2 stops at 65535.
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

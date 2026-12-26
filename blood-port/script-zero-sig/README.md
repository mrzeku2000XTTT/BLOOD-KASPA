# Script zero signature

Pinned Rusty Kaspa v2.3.0 `ZERO_SIG` in `crypto/txscript/src/lib.rs`
at `2607c4629fe3eddad4e957247c6955358fc96e04`.

`zero_sig` returns the 64-byte public constant. Every byte is `0x00`.
The length is 64.

This does not verify a signature. This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

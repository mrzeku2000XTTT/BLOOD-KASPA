# Script-number truthiness

Pinned Rusty Kaspa v2.3.0 `StackEntry::is_truthy` in
`crypto/txscript/src/data_stack.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`script_num_truthy` reads the byte string only. Empty is false.
Otherwise the last byte with its high bit cleared is the magnitude.
The value is true when that magnitude is nonzero, or when any earlier
byte is nonzero. There is no 8-byte limit. Negative zero, including a
lone `80` and `0080`, is false. A nonzero byte hidden under a zero
last byte, including `8000` and a leading `01` followed by eight zero
bytes, is true.

Pins: empty is false; `000000` is false; `0080` is false; `8000` is
true; `01` is true. Also `80` is false; `00` is false; `81` is true;
nine `00` bytes are false; `01` followed by eight `00` bytes is true.

This is not a script engine and not a signer. It does not turn the
bytes into an integer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

# ScriptBuilder add_i64 small-integer opcode

Pinned Rusty Kaspa v2.3.0 `ScriptBuilder::add_i64` fast path in
`crypto/txscript/src/script_builder.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`small_int_opcode` maps one `i64` to the single opcode byte that path
pushes. Value 0 is `Op0` (0). Value -1 is `Op1Negate` (79, `0x4f`).
Values 1 through 16 are `(80 + val)`: 1 is `Op1` (81, `0x51`) and 16 is
`Op16` (96, `0x60`). Every other `i64`, including -2 and 17, is none.

This does not encode wider script numbers, data pushes, `OpData`, or the
script builder size limit. It is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

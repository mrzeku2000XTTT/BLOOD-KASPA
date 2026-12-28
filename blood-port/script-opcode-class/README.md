# Script opcode class

Pinned Rusty Kaspa v2.3.0 `OpCodeMetadata` in
`crypto/txscript/src/opcodes/mod.rs` and `NO_COST_OPCODE` in
`crypto/txscript/src/lib.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`no_cost_opcode` is `0x60`. `is_push_opcode` is true when the opcode byte
is less than or equal to that value. That includes `OpReserved` `0x50`.
`is_disabled` is true for `OpLeft` `0x80`, `OpRight` `0x81`, `Op2Mul`
`0x8d`, `Op2Div` `0x8e`, `OpLShift` `0x98`, and `OpRShift` `0x99`.
`always_illegal` is true for `OpVerIf` `0x65` and `OpVerNotIf` `0x66`.
`is_conditional` is true for `0x63` through `0x68`.

`OpVer` `0x62` is not always illegal. `OpVerIf` `0x65` is both
conditional and always illegal. `OpRight` `0x81` is a disabled opcode.
These functions classify the opcode byte only. The script-number data
byte `0x81` is a different encoding.

Pins: `0x00` is push; `0x50` is push and not always illegal; `0x60` is
push; `0x61` is not push; `0x62` is not always illegal; `0x63` through
`0x68` are conditional; `0x65` and `0x66` are always illegal; `0x69` is
not conditional; `0x80`, `0x81`, `0x8d`, `0x8e`, `0x98`, and `0x99` are
disabled.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

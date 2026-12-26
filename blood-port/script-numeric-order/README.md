# Script numeric order

Pinned Rusty Kaspa v2.3.0 numeric opcode results in
`crypto/txscript/src/opcodes/mod.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`script_op_not` is `0x91` and returns 1 only for zero. `script_op_0notequal`
is `0x92` and returns 1 for every nonzero value, including negatives.
`script_op_booland` is `0x9a`. `script_op_boolor` is `0x9b`. Both treat
any nonzero i64 as true, so `-1` and `-2` together are true.

`script_op_numequal` is `0x9c`. `script_op_numnotequal` is `0x9e`.
`script_op_lessthan` is `0x9f`. `script_op_greaterthan` is `0xa0`.
`script_op_lessthanorequal` is `0xa1`. `script_op_greaterthanorequal` is
`0xa2`. `script_op_min` is `0xa3` and keeps the lesser value, including
when the two values are equal. `script_op_max` is `0xa4`.

`script_op_within` is `0xa5`. It returns 1 only when `value >= lower`
and `value < upper`. The upper bound is exclusive. `OpNumEqualVerify`
`0x9d` is not implemented here.

These functions do not read a stack. This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

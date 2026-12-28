# Script lock-time opcodes

Pinned Rusty Kaspa v2.3.0 `OpCheckLockTimeVerify` and
`OpCheckSequenceVerify` in `crypto/txscript/src/opcodes/mod.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`script_cltv_status` is opcode `0xb0`. Status 1 means the transaction
lock time and the stack operand are on different sides of
`500000000000`. Status 2 means the stack operand is greater than the
transaction lock time. Status 3 means the input sequence is
`18446744073709551615`. Status 0 means the opcode would succeed. The
type check comes first, then the stack comparison, then the sequence.

`script_csv_status` is opcode `0xb1`. A set disabled bit
`9223372036854775808` on the stack operand returns 0 immediately.
Otherwise a set disabled bit on the input sequence returns 1. Otherwise
status 2 means the masked stack value is greater than the masked input
value. The mask is `4294967295`.

This does not decide header finality. This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

# Script u64 little-endian pad

Pinned Rusty Kaspa v2.3.0 operand padding in
`crypto/txscript/src/opcodes/mod.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`OpCheckLockTimeVerify` is `0xb0`. `OpCheckSequenceVerify` is `0xb1`.
Both read the stack operand as a little-endian unsigned integer.
`script_u64_le_padded` rejects a length above 8. A shorter operand is
padded with zero high bytes. Empty is 0. `[0x01]` is 1. `[0x01, 0x00]`
is also 1. `[0x80]` is 128. Eight bytes ending in `0x80` are
`9223372036854775808`. Eight `0xff` bytes are
`18446744073709551615`. Nine bytes are rejected, including nine zeros.

This is not a script-number decoder. This does not decide finality.
This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

# Hash opcode script units

Pinned data-length pricing from Rusty Kaspa v2.3.0
`HashOpcodePricing::script_units_for_data` in
`crypto/txscript/src/opcodes/mod.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

Blake2b is 2 units per data byte. Blake3 is 1. SHA256 is 1. The multiply
is saturating on u64. For factor 1, the function returns `data_len`. For
factor 2, if `data_len` is greater than 9223372036854775807 it returns
18446744073709551615, otherwise it returns `data_len * 2`. It does not
multiply first and wrap. This charges the data length only.

| Length | blake2b | sha256 | blake3 |
| --- | --- | --- | --- |
| 0 | 0 | 0 | 0 |
| 1 | 2 | 1 | 1 |
| 3 | 6 | 3 | 3 |
| 1000 | 2000 | 1000 | 1000 |
| 9223372036854775807 | 18446744073709551614 | 9223372036854775807 | 9223372036854775807 |
| 9223372036854775808 | 18446744073709551615 | 9223372036854775808 | 9223372036854775808 |
| 18446744073709551615 | 18446744073709551615 | 18446744073709551615 | 18446744073709551615 |

| Opcode | Byte | Units per data byte |
| --- | --- | --- |
| OpBlake2b | 0xaa | 2 |
| OpBlake2bWithKey | 0xa7 | 2 |
| OpSHA256 | 0xa8 | 1 |
| OpBlake3 | 0xd9 | 1 |
| OpBlake3WithKey | 0xda | 1 |

This does not hash the bytes and does not implement those opcodes.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

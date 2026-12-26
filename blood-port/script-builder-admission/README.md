# ScriptBuilder admission

Pinned admission checks from Rusty Kaspa v2.3.0 `ScriptBuilder` in
`crypto/txscript/src/script_builder.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`MAX_SCRIPTS_SIZE` and `MAX_SCRIPT_ELEMENT_SIZE` are both 1000000.

`opcode_append_fits` is `add_op`. One more opcode fits only when
`script_len < 1000000`. The script is already full at 1000000.

`opcodes_append_fits` is the `add_ops` check. If `script_len + extra`
would exceed u64, it returns false. Otherwise it returns true only when
the sum is `<= 1000000`. Adding zero opcodes fits even when `script_len`
is 1000000.

`data_append_fits` is `validate_data_push`. The script budget is checked
first. If `script_len + encoded_size` would exceed u64, or the sum is
`> 1000000`, it returns false. Then if `payload_len > 1000000` it returns
false. Otherwise it returns true. Payload length 1000000 fits the element
cap.

The additions are not wrapped. This package does not build script bytes.

| Check | Call | Result |
| --- | --- | --- |
| add_op | opcode_append_fits(0) | true |
| add_op | opcode_append_fits(999999) | true |
| add_op | opcode_append_fits(1000000) | false |
| add_op | opcode_append_fits(1000001) | false |
| add_ops | opcodes_append_fits(0, 0) | true |
| add_ops | opcodes_append_fits(999999, 1) | true |
| add_ops | opcodes_append_fits(1000000, 0) | true |
| add_ops | opcodes_append_fits(1000000, 1) | false |
| add_ops | opcodes_append_fits(999998, 2) | true |
| add_ops | opcodes_append_fits(999999, 2) | false |
| add_ops | opcodes_append_fits(18446744073709551615, 1) | false |
| validate_data_push | data_append_fits(0, 1, 0) | true |
| validate_data_push | data_append_fits(999999, 1, 0) | true |
| validate_data_push | data_append_fits(1000000, 1, 0) | false |
| validate_data_push | data_append_fits(0, 1000000, 999995) | true |
| validate_data_push | data_append_fits(1, 1000000, 0) | false |
| validate_data_push | data_append_fits(0, 1, 1000000) | true |
| validate_data_push | data_append_fits(0, 1, 1000001) | false |
| validate_data_push | data_append_fits(0, 1000006, 1000001) | false |
| validate_data_push | data_append_fits(18446744073709551615, 1, 0) | false |

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

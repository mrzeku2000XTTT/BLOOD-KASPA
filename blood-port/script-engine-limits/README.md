# Script engine limits

Pinned public constants from Rusty Kaspa v2.3.0 `crypto/txscript/src/lib.rs`
at `2607c4629fe3eddad4e957247c6955358fc96e04`.

Each function returns the pinned number and does nothing else.

| Function | Rust constant | Value |
| --- | --- | --- |
| `max_script_public_key_version` | `MAX_SCRIPT_PUBLIC_KEY_VERSION` | 0 |
| `max_stack_size` | `MAX_STACK_SIZE` | 244 |
| `max_scripts_size` | `MAX_SCRIPTS_SIZE` | 1000000 |
| `max_script_element_size` | `MAX_SCRIPT_ELEMENT_SIZE` | 1000000 |
| `max_ops_per_script` | `MAX_OPS_PER_SCRIPT` | 1000000 |
| `sequence_lock_time_disabled` | `SEQUENCE_LOCK_TIME_DISABLED` | 9223372036854775808 |
| `sequence_lock_time_mask` | `SEQUENCE_LOCK_TIME_MASK` | 4294967295 |
| `lock_time_threshold` | `LOCK_TIME_THRESHOLD` | 500000000000 |
| `max_pub_keys_per_multisig` | `MAX_PUB_KEYS_PER_MUTLTISIG` | 20 |

`SEQUENCE_LOCK_TIME_DISABLED` is `1 << 63`. `SEQUENCE_LOCK_TIME_MASK` is
`0x00000000ffffffff`. The Rust name of the multisig cap is misspelled
`MAX_PUB_KEYS_PER_MUTLTISIG`. The Blood function uses the spelled name
`max_pub_keys_per_multisig` and still returns 20.

This is not a script engine and does not decide finality.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

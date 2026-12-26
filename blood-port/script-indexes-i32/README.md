# Script indexes from i32

Pinned Rusty Kaspa v2.3.0 `i32s_to_usizes` in
`crypto/txscript/src/opcodes/mod.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`script_indexes_from_i32` accepts a list of i64 values and returns those
values as u64 indexes only when every value is from 0 through
2147483647. The bound is inline. An empty list is an empty success.
`[0]` becomes `[0]`. `[1, 2]` stays `[1, 2]`. `[2147483647]` stays
`[2147483647]`. `[2147483647, 0]` stays that order.

`[-1]` is none. `[2147483648]` is none. `[0, -1]` is none, not a prefix
of `[0]`. `[-1, 0]` is none. `[1, 2147483648]` is none. `[i64 minimum]`
and `[i64 maximum]` are none.

This function does not read a stack. This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Pins

| Input | Result |
| --- | --- |
| empty | Some empty |
| `[0]` | Some `[0]` |
| `[1, 2]` | Some `[1, 2]` |
| `[2147483647]` | Some `[2147483647]` |
| `[-1]` | None |
| `[2147483648]` | None |
| `[0, -1]` | None |
| `[-1, 0]` | None |
| `[1, 2147483648]` | None |
| `[2147483647, 0]` | Some `[2147483647, 0]` |
| i64 minimum | None |
| i64 maximum | None |

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

# Script index from i32

Pinned Rusty Kaspa v2.3.0 `i32_to_usize` in
`crypto/txscript/src/opcodes/mod.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`script_index_from_i32` accepts an i64 and returns an index only when
that value is a non-negative i32. Zero becomes 0. One becomes 1.
`2147483647` becomes `2147483647`.

`-1` is rejected. `i32` minimum `-2147483648` is rejected.
`-2147483649` is rejected. `2147483648` is rejected because it is not
an i32. `i64` minimum and `i64` maximum are rejected.

This function does not read a stack. This is not a script engine and
not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

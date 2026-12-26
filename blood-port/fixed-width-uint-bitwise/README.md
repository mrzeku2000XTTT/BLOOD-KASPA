# Fixed-width Uint192, Uint256, and Uint320 bitwise operators

Pinned Rusty Kaspa v2.3.0 implements these three widths with one macro in
`math/src/uint.rs`. This package is `BitAnd`, `BitOr`, `BitXor`, and `Not`.
Add, subtract, compare, bit length, multiply, divide, shift, and `as_f64`
are not in this package.

Public bytes are most-significant-byte first. Limbs are little-endian
`u64` words, and each operator runs on one limb. Any other length,
including two different supported lengths, returns `None`.

`current_adoption_allowed()` and `live_sync_enabled()` are false. This
does not read a header, check proof of work, or rank blocks.

## Reference

Commit `2607c4629fe3eddad4e957247c6955358fc96e04`, `math/src/uint.rs`:
`BitAnd`, `BitOr`, `BitXor`, and `Not`.

The Python check masks unbounded integers to `2^(8 * width)`. Rust is a
test reference only.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

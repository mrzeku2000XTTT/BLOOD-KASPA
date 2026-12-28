# Fixed-width Uint192, Uint256, and Uint320 multiply, divide, and shift

Pinned Rusty Kaspa v2.3.0 implements these three widths with one macro in
`math/src/uint.rs`. This package is the multiply, divide, and shift slice.
Add, subtract, compare, bit length, and `as_f64` are not in this package.

Public bytes are most-significant-byte first. Limbs are little-endian
`u64` words. A shift count above `u32::MAX` is rejected. A count greater
than or equal to the width sets the overflow flag and reduces the count
modulo the width, which is `overflowing_shl` / `overflowing_shr` /
`wrapping_shl`.

`overflowing_mul` follows the pinned limb loop. A partial product whose
first limb would sit past the last word is not computed. That dropped
word does not set the overflow flag, so the high limb squared is `0`
with overflow false. The low words still match the mathematical product
modulo `2^(8 * width)`. Multiplication by `u64` keeps the full carry
word. Division by zero returns `None`; the pinned functions assert.

`current_adoption_allowed()` and `live_sync_enabled()` are false. This
does not read a header, check proof of work, or rank blocks.

## Reference

Commit `2607c4629fe3eddad4e957247c6955358fc96e04`:

- `math/src/uint.rs`: `overflowing_shl`, `wrapping_shl`, `overflowing_shr`,
  `overflowing_mul`, `carrying_mul_u64`, `overflowing_mul_u64`, `div_rem`,
  `div_rem_u64`

The Python check uses unbounded integers for the low words, quotient, and
remainder, and replays the pinned multiply loop for the overflow flag.
Rust is a test reference only.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

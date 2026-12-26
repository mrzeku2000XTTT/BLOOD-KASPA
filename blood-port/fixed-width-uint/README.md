# Fixed-width Uint192, Uint256, and Uint320 arithmetic

Pinned Rusty Kaspa v2.3.0 implements these three widths with one macro in
`math/src/uint.rs`. `BlueWorkType` is `Uint192` (24 bytes). Targets and
difficulty magnitudes use `Uint256` (32 bytes). `Uint320` is the 40-byte
sibling in the same macro. This package is that overflow, borrow, compare,
and bit-length behavior for a caller-supplied big-endian byte string.

Public bytes are most-significant-byte first. Limbs are added and compared
from the little end, which is what the reference does. A final carry or
borrow is the overflow flag. Saturating add returns every byte `0xff` after a
carry. Saturating subtract returns zeros after a borrow. Any other length,
including two different supported lengths, returns `None`.

`current_adoption_allowed()` and `live_sync_enabled()` are false. This does
not read a header, accumulate blue work, check proof of work, or decide that
a block outranks another. Multiplication, division, shifts, and `as_f64` are
not in this package.

## Reference

Commit `2607c4629fe3eddad4e957247c6955358fc96e04`:

- `math/src/uint.rs`: `overflowing_add`, `overflowing_sub`, `saturating_add`,
  `saturating_sub`, `Ord::cmp`, `bits`
- `consensus/core/src/lib.rs`: `pub type BlueWorkType = kaspa_math::Uint192`

The Python check uses unbounded integers, masks to `2^(8 * width)`, and also
replays the 32-bit half carry so that form is checked against the integer
result. Rust is a test reference only.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

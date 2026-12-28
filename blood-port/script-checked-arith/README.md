# Script checked arithmetic

Pinned checked i64 arithmetic used by the numeric opcodes in Rusty Kaspa
v2.3.0 `crypto/txscript/src/opcodes/mod.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`i64` min is -9223372036854775808. `i64` max is 9223372036854775807.
The helpers guard before the operation. They do not wrap.

`script_checked_add` returns none when `b > 0` and `a > max - b`, or when
`b < 0` and `a < min - b`. `min - b` fits for every `b < 0`, including
`b = min`, where it is 0.

`script_checked_sub` returns none when `b > 0` and `a < min + b`, or when
`b < 0` and `a > max + b`. `sub(min, min)` is 0. `sub(0, 1)` is -1.
`sub(min, 1)` is none. `sub(max, -1)` is none.

`script_checked_mul` returns none when the mathematical product is outside
`i64`. `mul(min, -1)` is none. `mul(min, 1)` is min. `mul(min, 0)` is 0.
`mul(max, 2)` is none. `mul(-2, 3)` is -6.

`script_checked_div` truncates toward zero. A zero divisor is none.
`min / -1` is none. `div(7, 2)` is 3. `div(-7, 2)` is -3. `div(7, -2)`
is -3. `div(-7, -2)` is 3.

`script_checked_rem` takes the sign of the dividend. A zero divisor is
none. `min % -1` is none, not 0. `rem(7, 2)` is 1. `rem(-7, 2)` is -1.
`rem(7, -2)` is 1. `rem(-7, -2)` is -1.

`script_checked_neg(0)` is 0. `script_checked_neg(5)` is -5.
`script_checked_neg(min)` is none. `script_checked_abs(0)` is 0.
`script_checked_abs(5)` is 5. `script_checked_abs(-5)` is 5.
`script_checked_abs(min)` is none.

This is not a script engine.
This is not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Pins

| Call | Result |
| --- | --- |
| add(1, 2) | Some(3) |
| add(max, 1) | none |
| add(min, -1) | none |
| add(-1, 1) | Some(0) |
| sub(0, 1) | Some(-1) |
| sub(min, 1) | none |
| sub(max, -1) | none |
| sub(min, min) | Some(0) |
| mul(2, 3) | Some(6) |
| mul(-2, 3) | Some(-6) |
| mul(max, 2) | none |
| mul(min, -1) | none |
| mul(min, 1) | Some(min) |
| div(7, 2) | Some(3) |
| div(-7, 2) | Some(-3) |
| div(7, -2) | Some(-3) |
| div(-7, -2) | Some(3) |
| div(1, 0) | none |
| div(min, -1) | none |
| rem(7, 2) | Some(1) |
| rem(-7, 2) | Some(-1) |
| rem(7, -2) | Some(1) |
| rem(-7, -2) | Some(-1) |
| rem(1, 0) | none |
| rem(min, -1) | none |
| neg(5) | Some(-5) |
| neg(0) | Some(0) |
| neg(min) | none |
| abs(-5) | Some(5) |
| abs(5) | Some(5) |
| abs(0) | Some(0) |
| abs(min) | none |

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

# Compute-budget covering script units

Pinned Rusty Kaspa v2.3.0 `ComputeBudget::checked_covering_script_units` and the compute-budget path of `ComputeCommit::allowed_script_units`.

One compute-budget unit is 100 grams, which is 10,000 script units. Every input receives 9,999 free script units before committed budget is charged. The covering budget is `ceil(saturating_sub(required, 9999) / 10000)`, and that quotient must fit in `u16`. With these constants the same value is `floor(required / 10000)` when the result is at most 65535. A required count of 9,999 still covers with budget 0. A count of 10,000 needs budget 1. Budget 65535 allows 655,359,999 script units. One more unit does not fit.

`allowed_script_units` is only the compute-budget arm: `budget * 10000 + 9999`. The v0 sigop-count arm is not this package.

The numbers are an offline mass-unit conversion. They are not script execution, not a mempool decision, not current virtual state, and not an adoption permit. `current_adoption_allowed` and `live_sync_enabled` stay false.

## Verification

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

Use an LF checkout for the byte checks (on Windows, clone with
`git -c core.autocrlf=false clone <url>`). The source manifest uses
case-sensitive ordering of relative paths with forward slashes.
Run `python -B test_verify.py` for the verifier regression tests.

The first command only needs Python. For both engines put Blood 0.0.22 on
`PATH` or set `BLOOD_EXE` to its absolute path. Native verification requires
Clang on `PATH` or an explicit `BLOOD_CC`. On Windows use an x64 Visual C++
developer prompt. The runner can also initialize the default VS 2022 Build
Tools installation.

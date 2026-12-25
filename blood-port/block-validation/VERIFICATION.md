# Actual verification receipt

Blood 0.0.22 (#22a8a91f, store vintage #97d9c993), privately staged Debian clang 19.1.7 (3+b1), Linux x86-64. This module's test runner staged exact canonical v0.9 header and proof implementation sources into a fresh temporary workspace only. BLOOD_OFFLINE=1, BLOOD_TOOLCHAIN_AUTO=0 and BLOOD_NO_VERDICT_CACHE=1.

All commands below exited 0. The final rerun after lint correction produced:

```text
python3 generate.py --check
fixtures ready: 5 genuine archived header vectors
ok: 5 independent archived proof levels, 3 deterministic negative cases

blood check
ok: check

blood test --engine vm
ok listed=0 picked=16 executed=16 passed=16 failed=0 skipped=0 refused=0

blood test --engine native --dev
ok listed=0 picked=16 executed=16 passed=16 failed=0 skipped=0 refused=0

blood test --engine native --release
ok listed=0 picked=16 executed=16 passed=16 failed=0 skipped=0 refused=0

blood lint
ok: 0 lint findings
```

These are 16 distinct test declarations, executed in three lanes, including five real previously captured TN10 header isolation/level checks. No live node connection, contextual validation, chain admission or transaction/funds operation was performed.

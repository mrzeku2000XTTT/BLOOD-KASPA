# Actual verification receipt — contextual-header-validation

Verified official Blood 0.0.22 (#22a8a91f, store vintage #97d9c993), privately staged Debian clang 19.1.7 (3+b1), Linux x86-64. The final test-only helper file lives in a test batch, not a production dependency. A fresh source-only common workspace ran under a private workspace temporary directory with BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1.

All commands exited zero:

```text
python3 generate.py --check
ok: 84 original selected-parent rows across 6 DAGs; 13 independent sampled-time cases

blood check
ok: check

blood test --engine vm
ok listed=0 picked=27 executed=27 passed=27 failed=0 skipped=0 refused=0

blood test --engine native --dev
ok listed=0 picked=27 executed=27 passed=27 failed=0 skipped=0 refused=0

blood test --engine native --release
ok listed=0 picked=27 executed=27 passed=27 failed=0 skipped=0 refused=0

blood lint
ok: 0 lint findings
```

19 generated declarations plus 8 focused declarations, in three execution lanes. The prior actual GHOSTDAG implementation derives fixture cumulative work and the expected selected-parent values are independent original JSON fields. Sample aggregation oracle compares actual Blood results; archived timestamps are supplied as a synthetic grouping and not a verified real network sample window. No independent DAA/window derivation, complete contextual consensus, node admission, network access, signing or real-funds operation.

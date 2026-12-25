# Actual verification receipt — block-body-validation v0.10

Blood 0.0.22 (#22a8a91f, store vintage #97d9c993), privately staged Debian clang 19.1.7 (3+b1), Linux x86-64. Final tests ran in a new source-only isolated workspace under a private scratch temp directory, with BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1.

All commands exited 0:

```text
python3 generate.py --check
ok: 33 independently generated body cases; 5 historical bodies

blood check
ok: check

blood test --engine vm
ok listed=0 picked=34 executed=34 passed=34 failed=0 skipped=0 refused=0

blood test --engine native --dev
ok listed=0 picked=34 executed=34 passed=34 failed=0 skipped=0 refused=0

blood test --engine native --release
ok listed=0 picked=34 executed=34 passed=34 failed=0 skipped=0 refused=0

blood lint
ok: 0 lint findings
```

These are 34 distinct declarations in three execution lanes, including five sampled genuine archived non-genesis body representations and deterministic synthetic verification cases. No real-funds actions, signing, live networking, script execution or chain-admission claim.

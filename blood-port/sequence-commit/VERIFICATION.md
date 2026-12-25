# Verification receipt — sequence-commit

- Verified official Blood compiler: `blood 0.0.22 (#22a8a91f, store vintage #97d9c993)`.
- Verified isolated native compiler: `Debian clang version 19.1.7 (3+b1)`.
- Test copy contained exactly the module's .blood source files, with fresh Blood store and `BLOOD_NO_VERDICT_CACHE=1 BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0`.
- All commands returned exit 0:

```text
python3 oracle.py --check
ok: 26 upstream anchors and generated fixtures agree with independent oracle

blood check
ok: check

blood test --engine vm
ok listed=0 picked=50 executed=50 passed=50 failed=0 skipped=0 refused=0

blood lint
ok: 0 lint findings

blood test --engine native --release
ok listed=0 picked=50 executed=50 passed=50 failed=0 skipped=0 refused=0

blood test --engine native --dev
ok listed=0 picked=50 executed=50 passed=50 failed=0 skipped=0 refused=0
```

This receipt records actual VM/native fixture runs on this code, not live network acceptance. No WASM build, full node, consensus-state validation, Rust execution, keys or signing.

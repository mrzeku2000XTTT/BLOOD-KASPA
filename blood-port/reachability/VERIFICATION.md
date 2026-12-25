# Actual verification receipt: reachability v0.9

Compiler: official Blood 0.0.22 (#22a8a91f, store vintage #97d9c993).
Native toolchain: isolated Debian clang version 19.1.7 (3+b1).
Final source tests ran from a fresh temporary copy with no previous Blood store and BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1.

```text
python3 oracle.py --check
ok: 12 upstream fixtures; 484049 DAG membership bits; 1932 selected-chain bits

blood check
ok: check

blood test --engine vm --timeout 180
ok listed=0 picked=19 executed=19 passed=19 failed=0 skipped=0 refused=0

blood lint
ok: 0 lint findings

blood test --engine native --dev --timeout 180
ok listed=0 picked=19 executed=19 passed=19 failed=0 skipped=0 refused=0

blood test --engine native --release --timeout 180
ok listed=0 picked=19 executed=19 passed=19 failed=0 skipped=0 refused=0
```

All exit 0. Blood computes each actual mask at runtime; only expected masks and input graph encoding were generated in Python. This is 19 distinct test declarations in three backends, with full small-graph and sampled larger-graph membership checks, not a full Kaspa consensus or interval-store verification.

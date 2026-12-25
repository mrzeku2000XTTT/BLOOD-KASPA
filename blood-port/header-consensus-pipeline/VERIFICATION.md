# Local verification

Compiler Blood 0.0.22 (#22a8a91f, store vintage #97d9c993), private native clang
19.1.7 staged in parent workspace, x86-64 Linux. Offline; no live peer,
network fetch, signing, mining, keys or system installation.

Executed source-only integrated workspace using `test.sh` (original dependency
sources unchanged):

```
ok: five canonical public archive records and independent synthetic fork
ok: check
ok listed=0 picked=15 executed=15 passed=15 failed=0 skipped=0 refused=0  # VM
ok listed=0 picked=15 executed=15 passed=15 failed=0 skipped=0 refused=0  # native dev
ok listed=0 picked=15 executed=15 passed=15 failed=0 skipped=0 refused=0  # native release
ok: 0 lint findings
```

Public archive final gate: 5 actual candidate isolation + PoW successes, each
correctly fails closed on missing actual ancestor context. Synthetic positive
cases are *context-only*; no real complete public predecessor set is provided.
The composed function's PartialPass is intentionally not a complete consensus
acceptance verdict. Root anchor/caches are trusted input with explicit scope;
see README for unavailable full-state rules.

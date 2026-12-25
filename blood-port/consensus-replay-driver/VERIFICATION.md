# Local verification

Blood 0.0.22 (#22a8a91f, store vintage #97d9c993), parent workspace staged
native Clang 19.1.7, x86-64 Linux. Existing dependency sources unchanged,
pure offline immutable preview only.

```
ok: independent signed-reference before/after MuHash, wrong-key prestate, and deterministic receipt digest
ok: check
ok listed=0 picked=8 executed=8 passed=8 failed=0 skipped=0 refused=0  # VM
ok listed=0 picked=8 executed=8 passed=8 failed=0 skipped=0 refused=0  # native dev
ok listed=0 picked=8 executed=8 passed=8 failed=0 skipped=0 refused=0  # native release
ok: 0 lint findings
```

Actual original upstream public signed reference, synthetic supplied
prestate/source header/POV:
- Independent MuHash before:
  e52b155730036b8300e5d39105b41d855717756262e5684170fa2700cd6e7817
- Independent MuHash after:
  638966c28a01602d695d69bbcaaabce08121c8c105f169114c89dd95f4dac3aa
- 765-byte local deterministic receipt, keyed digest:
  e5260e1898915723252bc4152d9f9ca1de9f8926d6f375f87161f06f2e87580f
- Actual preview fee 10000; storage 144; compute 2036; transient 1264.

Matching incorrect-key prestate root does not authorize signature.
Root mismatch, wrong packet/order, duplicate, missing trust,
and later unsupported source all refuse receipt. No partial state
escapes. Optional real rolling-MuHash cross-check executes on the same
independently predicted rows and diff, with the inverse isolated from
signature work for bounded VM; it is not a separate authorized replay
test. No positive real complete chain context or full admission claim.

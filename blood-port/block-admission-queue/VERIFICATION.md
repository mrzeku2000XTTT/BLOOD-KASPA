# Local verification

Blood 0.0.22 (#22a8a91f, store vintage #97d9c993); parent workspace staged
native Clang 19.1.7, x86-64 Linux. All public source and vector checks use
existing immutable fixtures only.

```
ok: 12 independent dependency order vectors, 3 complete public same-block queues, 1 committed invalid synthetic body
ok: check
ok listed=0 picked=21 executed=21 passed=21 failed=0 skipped=0 refused=0  # VM
ok listed=0 picked=21 executed=21 passed=21 failed=0 skipped=0 refused=0  # native dev
ok listed=0 picked=21 executed=21 passed=21 failed=0 skipped=0 refused=0  # native release
ok: 0 lint findings
```

An early all-in-one public test consumed the VM's 64 MiB per-test byte
budget; the independent public tests were separated, and repeated dependency
checks use the smaller unchanged complete public one-transaction fixture.
The final unmodified compiler limits executed every test. All production
package sources are the exact prior implementations staged in source-only
workspace.

Actual queue attempts on public witnesses use genuine isolation, PoW and
body results, then safely block on absent authenticated historical
context. The local stage truth-table checks are deliberately separate
constructed outcome tests; they do not represent passing real current
header consensus or full block admission.

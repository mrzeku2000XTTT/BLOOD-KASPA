# VM verification

Package `kaspa_nonzero_append_rule`. Blood 0.0.22 at `C:\Users\mrzek\.blood-0.0.22\bin\blood.exe`. Engine `vm` only. Native was not run.

Environment: `BLOOD_OFFLINE=1`, `BLOOD_TOOLCHAIN_AUTO=0`, `BLOOD_NO_VERDICT_CACHE=1`. Working directory: `blood-port/next-tn10-nonzero-append-rule`.

```
blood test --engine vm
ok listed=0 picked=22 executed=22 passed=22 failed=0 skipped=0 refused=0
```

```
blood check
ok: check
```

```
blood lint
ok: 0 lint findings
```

Pass count: 22 passed, 0 failed. Lint findings: none.

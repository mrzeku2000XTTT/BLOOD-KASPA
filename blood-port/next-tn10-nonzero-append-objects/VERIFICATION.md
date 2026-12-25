# Object-pin verification

Package `kaspa_nonzero_append_objects`. Blood 0.0.22 at `C:\Users\mrzek\.blood-0.0.22\bin\blood.exe`. This pins digests. It does not write a data directory and it does not raise the parity score.

Environment: `BLOOD_OFFLINE=1`, `BLOOD_TOOLCHAIN_AUTO=0`, `BLOOD_NO_VERDICT_CACHE=1`. Working directory: `blood-port/next-tn10-nonzero-append-objects`.

```
blood test --engine vm
ok listed=0 picked=11 executed=11 passed=11 failed=0 skipped=0 refused=0
```

```
blood check
ok: check
```

```
blood lint
ok: 0 lint findings
```

Native engine, after Clang 23.1.7 and Windows SDK 10.0.26100 were installed, with `vcvars64.bat` and `BLOOD_CC=C:\Program Files\LLVM\bin\clang.exe`:

```
blood test --engine native
ok listed=0 picked=11 executed=11 passed=11 failed=0 skipped=0 refused=0
```

Pass count: 11 passed, 0 failed, on both engines. Lint findings: none. Native here means the admission predicate linked and ran. It is not an archive append commit.

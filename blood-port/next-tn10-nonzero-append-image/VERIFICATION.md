# Image verification

Package `kaspa_nonzero_append_image`. Blood 0.0.22 at `C:\Users\mrzek\.blood-0.0.22\bin\blood.exe`. These are the selected-chain snapshots, their KBBREDO1 objects, and the seven changed state-shard objects. They are not a disk commit and they do not raise the parity score.

Environment: `BLOOD_OFFLINE=1`, `BLOOD_TOOLCHAIN_AUTO=0`, `BLOOD_NO_VERDICT_CACHE=1`. Working directory: `blood-port/next-tn10-nonzero-append-image`.

```
blood test --engine vm
listed=0 picked=12 executed=11 passed=11 failed=0 skipped=0 refused=1
```

Exit code 2. The cold temp-dir test is refused: host effects require native execution. The other eleven tests passed.

```
blood check
ok: check
```

```
blood lint
ok: 0 lint findings
```

Native engine, with `vcvars64.bat` and `BLOOD_CC=C:\Program Files\LLVM\bin\clang.exe`:

```
blood test --engine native
ok listed=0 picked=12 executed=12 passed=12 failed=0 skipped=0 refused=0
```

Native pass count: 12 passed, 0 failed. The extra test writes the two map objects and seven shard objects into a temp directory and reads them back. Lint findings: none.

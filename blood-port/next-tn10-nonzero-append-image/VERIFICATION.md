# Image verification

Package `kaspa_nonzero_append_image`. Blood 0.0.22 at `C:\Users\mrzek\.blood-0.0.22\bin\blood.exe`. These are the selected-chain snapshots, their KBBREDO1 objects, and the seven changed state-shard objects. They are not a disk commit and they do not raise the parity score.

Environment: `BLOOD_OFFLINE=1`, `BLOOD_TOOLCHAIN_AUTO=0`, `BLOOD_NO_VERDICT_CACHE=1`. Working directory: `blood-port/next-tn10-nonzero-append-image`.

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

Native engine, with `vcvars64.bat` and `BLOOD_CC=C:\Program Files\LLVM\bin\clang.exe`:

```
blood test --engine native
ok listed=0 picked=11 executed=11 passed=11 failed=0 skipped=0 refused=0
```

Pass count: 11 passed, 0 failed, on both engines. Lint findings: none. The eleven tests are the two map images, the two map objects, and the seven state-shard objects.

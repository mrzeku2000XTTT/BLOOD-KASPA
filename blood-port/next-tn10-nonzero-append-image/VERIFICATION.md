# Image verification

Package `kaspa_nonzero_append_image`. Blood 0.0.22 at `C:\Users\mrzek\.blood-0.0.22\bin\blood.exe`. These are the selected-chain snapshots, their KBBREDO1 objects, the seven changed state-shard objects, and the fifty-seven unchanged revision-0 shard objects. They are not a disk commit and they do not raise the parity score.

Environment: `BLOOD_OFFLINE=1`, `BLOOD_TOOLCHAIN_AUTO=0`, `BLOOD_NO_VERDICT_CACHE=1`. Working directory: `blood-port/next-tn10-nonzero-append-image`.

```
blood test --engine vm
listed=0 picked=70 executed=68 passed=68 failed=0 skipped=0 refused=2
```

Exit code 2. Both cold temp-dir tests are refused: host effects require native execution. The other sixty-eight tests passed.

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
ok listed=0 picked=70 executed=70 passed=70 failed=0 skipped=0 refused=0
```

Native pass count: 70 passed, 0 failed. One test writes the two map objects and seven changed shard objects into a temp directory and reads them back. Another writes all 64 shard objects into one temp directory, reads each file back, and checks SHA-256 and length against the `child_shards()` entries. Lint findings: none.

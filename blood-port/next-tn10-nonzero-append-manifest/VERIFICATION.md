# Manifest verification

Package `kaspa_nonzero_append_manifest`. Blood 0.0.22 at `C:\Users\mrzek\.blood-0.0.22\bin\blood.exe`. This is the row 695 KBBIDX64 state manifest. It is not a disk commit and it does not raise the parity score.

Environment: `BLOOD_OFFLINE=1`, `BLOOD_TOOLCHAIN_AUTO=0`, `BLOOD_NO_VERDICT_CACHE=1`. Working directory: `blood-port/next-tn10-nonzero-append-manifest`.

```
blood test --engine vm
listed=0 picked=15 executed=13 passed=13 failed=0 skipped=0 refused=2
```

Exit code 2. The cold temp-dir test and the store-name stage are refused: host effects require native execution. The other thirteen tests passed.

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
ok listed=0 picked=15 executed=15 passed=15 failed=0 skipped=0 refused=0
```

Native pass count: 15 passed, 0 failed. One test writes the manifest into a temp directory and reads it back. The store-name stage writes it as `state-manifest-fa3581e4d54bf30e6ead827c9b0f7a48afb7876b393a5e09b637abfda8bbe0e1`, reads it with the nofollow reader, and refuses `reorg-active.marker`. Lint findings: none. The manifest digest is `fa3581e4d54bf30e6ead827c9b0f7a48afb7876b393a5e09b637abfda8bbe0e1`.

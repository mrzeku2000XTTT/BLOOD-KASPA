# Actual Blood 0.0.22 final verification

- Check passed and zero package lint findings; pinned toolchain.
- VM 2/2 passed, native release 3/3 passed. Native real archival
  source/child validation, 6,820-row persisted state, exact roots/sequence/
  identity, four atomic generations and all 256 independent image hashes.
- Native executable built with the actual Blood compiler, then real
  subprocess crash and two independent process restarts succeeded.
  The test runner kills only its own child **after 2 of 5 changed
  shard objects have been stably written and before the sole pointer
  changes**. Initial active pointer matched oracle before/after
  SIGKILL; exactly 66 immutable shard objects remained. A fresh
  process verified the old pointer, resumed remaining writes and
  committed the precise row5000 manifest (69 objects). A second fresh
  process reopened and decoded all 6,820 records, rebuilt actual
  native BTreeMap and checked complete original canonical UTXO root.
  No claim of physical power-loss recovery during a filesystem write.
- No change to prior packages. Initial optional crash executable
  attempts hit a manifest sed typo and direct entry service-wiring/
  generics refusal; the explicit root `main` was corrected. Only
  final successful tests counted.

Final actual tool output:

```
ok: check
ok: 0 lint findings
ok listed=0 picked=2 executed=2 passed=2 failed=0 skipped=0 refused=0

native actual 6820-row copy-on-write indexed archive reorg restart and durable global activation PASS
vm compact generation manifest exact reuse and malformed refusal PASS
vm linear sorted diff same-key value replacement and concentrated shard bound PASS
ok listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0

ok: built kaspa.archive_indexed_disk.main
SIGKILL after 2/5 staged shards: old active pointer intact, 66 shard objects
Fresh process resumed remaining immutable writes and activated exact row5000 manifest
Second fresh process rebuilt all 6820 disk records and verified original root
```

## Explicit cross-package authority privacy audit

All non-public production helpers were changed to explicit `priv fn` (public API and exact fixture bytes unchanged), since Blood 0.0.22 bare functions are externally reachable. Typecheck/lint0 and all positive regressions were rerun. VM2/2, native3/3, real SIGKILL/restart passed; archive_indexed_disk.seal refused unbound_name in tn10-sync-progress-store privacy probe.

Post-fix production source SHA-256:

```
03bd886fa98b73596cbf5b398593c277228a54179edbec5829adca436298ca38  index.blood
07435717afd074dc1a0d80b0551142bf82b9952c4863899782fa16eb8a70f6e8  disk.blood
```

## Immutable generation read accessor regression
Appended reopen_generation: full original Witness and exact immutable digest required; does not change write behavior or active pointer. Actual original VM2/2, native release3/3, check/lint0, and real SIGKILL/restart all passed again on the updated source. Interrupted after 2/5 changed shards; fresh process completed exact row5000 and second fresh process reconstructed all 6,820 rows/verified original root. The node-checkpoint-catalog combined native and independent crash tests also exercised the new accessor across immutable old and exact new selections. Updated disk.blood SHA256: 3a9974b639977a30863d433c01934f600f0084881aed866242aeda3d4704ff60. Existing index.blood and independent byte fixtures unchanged.

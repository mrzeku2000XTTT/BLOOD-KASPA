# Final verification

Actual pinned Blood 0.0.22 source-only isolated workspace; native clang19
release engine. Final `blood check` passed and package lint had zero
findings. VM 2/2 passed; native release 4/4 passed, including original
422-row and 1,073-row archival persistence tests. No live IO except the
private temporary files.

The initial native run passed the 1,073-row case but failed the
422-row generation digest: physical shard batch ordering was not
canonical. It was corrected by sorting all physical rows by their
exact compressed keys before emitting redo batches; final native
rerun passed all 4. An intermediate VM check exhausted its byte cap
on an inverse commitment calculation; final VM scope is explicitly
the bounded physical codecs and zero-net-delta marker transition,
while complete forward/inverse MuHash transitions are native-tested.
No refused or failed final tests.

Tests used independent 10-generation manifest and 160 after-image
SHA-256 expectations, real archived witnesses, actual stable disk
writes, staged partial/full before activation, exact retry/reopen,
corrupt unactivated object refusal, corrupt active shard refusal.
This is simulated interruption at explicit staging boundaries plus
real temp-file corruption, not a physical hardware power-cut test.

Native test tool emitted:

```
native actual 1073-row nonzero-mass accepted witness persists and reverses global manifest PASS
native actual 422-row archive branch reorg and global durable shard atomic activation PASS
vm bounded exact shard manifest and replay including same-outpoint metadata update PASS
vm sharding refuses a single over-capacity partition PASS
ok listed=0 picked=4 executed=4 passed=4 failed=0 skipped=0 refused=0
```

Final VM tool emitted:

```
ok: check
ok: 0 lint findings
ok listed=0 picked=2 executed=2 passed=2 failed=0 skipped=0 refused=0
```

## Explicit cross-package authority privacy audit

All non-public production helpers were changed to explicit `priv fn` (public API and exact fixture bytes unchanged), since Blood 0.0.22 bare functions are externally reachable. Typecheck/lint0 and all positive regressions were rerun. VM2/2, native4/4; cross-package archive_shards.seal refused unbound_name with external probe.

Post-fix production source SHA-256:

```
df87124d5be8aea028a8d255bccca82e8f29724fb9d2577f84d1801d84df42af  shards.blood
5539355488cee39a9c87f946cd4cc2c342d650dae0605a1d5bd994bec85c9870  disk.blood
```

# Actual verified native result

Blood 0.0.22 / native Linux release, clang/LLVM 19.1.7.
The exact staged source passed the live-client checker. The complete and
live-client packages have zero lint findings; scaled emits one non-error
scalar-copy annotation advice for the public query report
`AncestorAtRange` (no correctness or compile failures). The current missing
pruning-point test passed VM **1/1** and native release **1/1**. Outside package
compiler privacy refusals passed **4/4**.

A new actual isolated native v11 bidirectional h2c connection passed:
**456** exact application frames, native producer PID distinct from consumer,
matched Pong, exact consumer request = producer receive bytes, and same
native process holds actual received opaque Review, validates contextual
reference gate and enters the existing archive body/accepted-state journal.
The actual native receipt checked all prior protocol/raw source comparisons,
complete significant raw/hex response absence in both executables and all
consumer-local inputs (169), and exact physical state bytes: **8 proof
files, 35 state files**, including original high320 with 422 canonical UTXOs
and root `7524f943ed2312e2395236e0b86ce33a59ba7b225a71650a554f0e2f6ea693c1`.
Runtime wall 17.167s for this case; not a throughput benchmark. Only
loopback interface present, no public peer.

- Actual runtime record `VERIFICATION.json`:
  `19d49495fbd69e54468f2756a299f04b690d7cf1e086dd7b8a42ba4a51e354eb`.
- Native range context digest:
  `3ac667e5c0ddd00a0faa80e4857a4dc0b43444063a0bfc4c34773a8d91c454f4`
  agrees with the independent Python source and observed-wire oracle.
- Same-running joined identity:
  `59aa81875e09f8be534a8970f2677e8c375dd94450878dac11e588d39496b266`.
- Actual range partitions 115 into 6 already trusted anticone bodies
  and 109 new contextual checks; 5 actual valid DAG-future/selected-chain
  exceptions. Proof point206→high320 path42 verifies selected and DAG
  ancestry where supported. All new merge/finality context roots ORIGIN.
- New exact received event vector SHA-256
  `83cc5e64171a9d85789c66ba3e9ffb813f63850408ec12a7d2b4a280e1cb7608`
  (serialized JSON event array) matches the independently published raw
  capture's event array byte-for-byte. Source raw capture SHA
  `93bee72c5d15debdd9caa30d28b53a4cf1ac1be81febdac6211cc4ff5bfa9983`.
  Raw frames are already preserved in the earlier published original
  artifact and not copied in this package.
- Production native consumer binary SHA
  `c1a874ec126ea472f6d5a6e3982728dc3b4857a80d9a8d258a29d84d1fdef5cd`;
  prior exact producer rebuild SHA
  `e2da4e61c8977ca159804c01efea5a01d7975f7dddca886f914d42d71f303dd5`.
  No binary checked in.

The archive-only proof gate is before the original archive state writer in
the staged same-running handoff. Proof evidence storage is still separately
ordered, not cross-store atomic. Original reference source is skip-PoW,
actual historical block validity/finalized status is not authorized, and
all current-admission and active-current-state-write flags are false.

# BK005 / PR150 cleanup correction — independent source and ownership addendum

**Source-only, unexecuted.** This addendum follows [architect review
8141183178](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/150#issuecomment-8141183178).
The review found a concrete owned-child registration/cleanup defect in
the prior disabled driver. The earlier proposal states the intended
cleanup contract, **not** established runtime behavior. Do not use its
old static checklist as proof that this ownership defect is fixed.

## Frozen source and current ownership

The exact precorrection [PR150 head
627d6500](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/627d6500ad3d651e0ddcd81fb4214ac8a193442d)
adds 27 files to [frozen PR143
15b0559](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/15b0559d9adaf61dab7cd998f84fc6442b7655fa);
all 27 remote Git blobs, lengths and SHA-256s match the retained
source-only ZIP `60049b724409ade704823dfe1a9671c5385c6ab69fe4e4c2c542b18b5e39325e`
and its manifest. Frozen parent [PR138
40323ee](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/40323ee047b85cd1c022eed0c49a545a8bbdb00d)
and PR143 still have these exact heads, both unmerged. Preserve all
prior 27 paths and all earlier parent/child source and receipts.

[Current main
12ebaa22](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/12ebaa227fa748b1707a8ee31d8bc90e9ebab33c)
changed only `ARCHITECT.json` since observation `639e2b0b986121b6742c2fd0ebd6966ad7d8ec5e`:
+110 / −81 lines, old Git blob
`63ead9428e040269fc74cb5c2850f28d097dcd56` to new
`db322fa4217497fd8e2e88891677fafd0a45f9fb`. No lifecycle source overlap.
The shared queue assigns Grok BK-GROK-009, same PR147 typed Borsh;
BK-GROK-010 remains queued for separately assigned historical DAA.
Ivy owns BK-IVY-RECONCILE-005, same PR150 **source-only** review.
The independent PR138 binary-identity hold and the separately held
58-path supplement remain; no equality waiver, retained-binary
substitution, merge, or alternate primitive PR.

## Unchanged independently verified static boundaries

- Exact Rust reference `2607c4629fe3eddad4e957247c6955358fc96e04`.
  All 12 prior Rust and 9 prior Blood source/reference pins rehashed
  unchanged. The original Tonic H2 setup versus post-RPC router ownership
  and separate listener/peer cleanup references are unchanged. No upstream
  counterpart established for the restricted lab's 1,170-second total cap.
- Frozen production provider SHA-256
  `6a45d24e21d05bc840c5b267037d787dcd53a8571f6dbf80ebb3a73d415abcac`.
  V2 test-only patch
  `6105d1ed038c81f95cf1c569668e323f1b7276411fe1cfef8c17e2a0f3720eb3`,
  fixture source
  `aa2239997bf6f037f20f30e13009f85683f9b67ebe7a5785b1b29d956d370acc`,
  386-path fixture ledger
  `53c28d66ef7c67f90da61bf333150b0e5efd90d31d22a33da4c0319b135615fe`.
  Removing its private fixed-index wrapper and restoring one accept call
  yields production bytes exactly. Caps remain 2 active/reserved, 13
  finite accepts, 90s slot, 1,170s service loop, 2ms poll and original
  archival authority gates. The modeled setup result is not a natural
  OS setup failure.
- Standalone numeric model remains five proposed test groups / 41
  assertions, all unrun. It is not a provider-used helper and establishes
  no actual global elapsed crossing or hard wall.
- Versioned replacement driver should record each owned successful Popen
  immediately, ensure independent stop attempts for every owned child,
  aggregate any cleanup errors and fail closed. Both disabled entry
  points must remain disabled; exact derivative driver review belongs
  to its own worker, not this source-provenance addendum.

Complete exact manifest, prior pins, queue and scope:
[PR150-CORRECTION-PROVENANCE.json](PR150-CORRECTION-PROVENANCE.json),
SHA-256 `5a0059d159f4fac47214c0aaed6206e670d310f6f51f51c6d99b118d852cdfa3`.
No driver import, compiler, fixture/socket execution, altered frozen source,
publication or new runtime claim.

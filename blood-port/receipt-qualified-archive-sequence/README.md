# Receipt-qualified archival sequence replay

Connect the existing header/body-bound sequence join to the **actual** original archive replay, rather than exposing another caller-controlled ordinal projection.

Within the pinned archive_ordinary_later replay, the established historical_later.accept_child returns its opaque ChildProof only after checking the original source roster, actual own and accepted-past transaction witnesses, original UTXO transition and successor commitment. The existing checked_sources still verifies **both IDs and full hashes**, exact accepted/declined ordinal order, and complete membership of the actual checked block bodies.

The staged extension:

1. Checks the ChildProof child identity, row, and exact UTXO root against the verified archive context.
2. Re-binds each actual transported source header/body to its original content ID and Merkle root. Uses the exact already-checked accepted ordinals, with selected source coinbase, and calls header-bound-sequence-join.project_source. Compares every resulting transaction ID, lane, version, ordinal, work and miner payload against the originally checked source.
3. Invokes header-bound-sequence-join.preview_sequence on the existing selected-parent branch and original bound child content. Verifies the original declared sequence, parent commitment, context and inactivity shortcut. The new branch becomes the actual next diagnostic replay branch only when the independent typed join passes.
4. Leaves the existing actual reward validation, UTXO state proof and history rules in place. Diagnostic receipts add qualified source/accepted/declined counts.

The exact earlier archival implementation and immutable source files are not modified in the repository. Staging checks source hashes, deduplicates identical parser/transaction/work modules by byte equality and normalizes only temporary manifest aliases. It adds the new gate after actual receipt qualification, not before.

## Verified full original archive

Pinned Rusty Kaspa v2.3.0, commit 2607c4629fe3eddad4e957247c6955358fc96e04; original Custom450 archive SHA-256 b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970.

The native release verifier runs the original full 320-row archive replay. The new adapter handles all **99** children 222–320 (93 multi-source merges), 278 source appearances and 278 accepted ordinary transaction occurrences, zero declines, 99 child own signed-transaction witnesses. Every original independent row receipt still matches. Last state is 422 UTXOs, commitment 7524f943ed2312e2395236e0b86ce33a59ba7b225a71650a554f0e2f6ea693c1; sequence 3e49d1335e17301a0e36d3400a1818b18920f9664f0fe11950a0d7381094067d.

The negative test re-obtains the actual row222 opaque ChildProof with five accepted ordinary transactions, checks the positive join, then holds that exact proof and original context fixed while swapping two genuine sources, modifying a source header, and substituting a different child. All three refuse.

Native release 2/2; VM scope/incomplete initial-prefix refusal 1/1 (the full archive is intentionally tested in native mode); compiler check and lint pass. No assertion that this archival configuration is normal network consensus: the original pinned archive skips PoW, uses its custom 1-BPS parameters and only supported historical transaction/profile rules. No current-network authority, new signatures, peer connections, persisted node state, mining, or funds. This is a scoped integration gate for future consensus composition, not generic live block admission.

## Reproduce

Requires the previously verified header-bound-sequence-join sibling package, verified Blood 0.0.22 and native LLVM toolchain. All test calls use isolated Linux network namespaces, fresh workspace/database:

    python3 blood-port/receipt-qualified-archive-sequence/verify.py --blood /absolute/path/to/blood --receipt /tmp/archive-sequence.json

Optional --prefix 223..320 restricts the original archive prefix for faster local review. The checked-in receipt verifies the complete 320-row scope.

# Integrated archive proof, retained context, ordinary IBD and state journal

**Original Custom450 skip-PoW archival laboratory only. No current
Testnet-10 synchronization or current consensus admission.**

This is a source-only additive **single native Blood consumer of real
previously observed wire transcripts**. It composes the frozen components
rather than implementing parallel substitute storage, networking, body,
or crypto logic:

1. `archive-pruning-bundle-loopback`: actual native isolated h2c stream,
   317 application events. Expected original compact proof and all
   255 levels, trusted-data metadata and 198 real original archival
   UTXO records. The prior observer independently checks exact
   proof geometry/rosters, route, wire, typed UTXO root, and scope.
2. `archive-pruning-bundle-durable`: exact original proof/trusted/UTXO
   stages at revisions0..3, content-addressed original raw observed bytes.
   Existing proof-stage journal replays the original receiver state machine.
3. `archive-observed-trusted-retained-context`: the actual persisted raw
   trusted substream (including the actually sent request, not a synthesized
   one) is identical to the independently observed 57-event transfer.
   The native retained gate finds the genuine missing PMT history at
   row211 (7 samples), then uses the explicit **original archived
   supplementary context of 134 rows** to validate 109 new contexts.
4. `archive-ibd-proof-backed-replay`: a distinct actual isolated native
   ordinary IBD transfer with 139 application events. Reconstruct original
   full 320 body rows using the exact 115 received bodies and independently
   pinned 205-body local complement. Verify accepted-past state, signatures,
   sequence commitments and prior IBD state-machine gates.
5. New exact cross-links verify the seven actual full trusted block body's
   canonical transaction preimages, IDs, full hashes, headers and Merkle
   roots against the same sealed body history. Independently compare all
   **198 complete received typed UTXO records** (not just a root/count)
   with the sealed original pruning point206 snapshot and rebuild MuHash.
6. Only this complete opaque typed join can seed/advance the existing
   scope3 16-shard archival checkpoint/WAL engine: point206 (198 UTXOs)
   → high320 (422 UTXOs), independently exact root and sequence, then
   optionally exact inverse at revision2.

There are two distinct **prior actual isolated transport sessions**,
not a claim that all 456 application events came from one live session.
The 317-phase pruning/metadata/UTXO transfer itself was one native
bidirectional stream. The single native consumer here **replays actual
observed raw frames offline**, rechecks both independent evidence stores,
and uses the existing durable engine. No complete received original
response body or metadata file is embedded into the executable.

The proof-stage store is complete before any archival state write. Both
stores use their existing exact single-writer durable mechanisms; there
is no new cross-store atomic pointer transaction. Cold reopen requires
complete pointer-bound proof/trusted/UTXO evidence and full verified body
history again. A rollback/incomplete proof phase refuses state access even
if previously verified archival state remains present. A wrong body
transcript does not seed the state store. The earlier independent tests
demonstrate controlled real process-kill durability of each component,
not proof of power-failure atomicity or a synchronized live node.

The explicit original source supplement is essential for the positive
historical case. The minimal metadata alone is insufficient and cannot
authorize ordinary/current state; no current network proof or current
predecessor history is manufactured.

## Reproduce

With pinned Blood 0.0.22 and verified Clang/LLVM19:

```sh
ACTUAL_PRUNING_BUNDLE_RECEIPT=/path/to/ACTUAL-PRUNING-BUNDLE.json \
ACTUAL_ARCHIVE_IBD_RECEIPT=/path/to/ACTUAL-ARCHIVE-IBD.json \
./test.sh
```

The independent generators provide only pinned source/plan and original
local-complement data to the consumer. The runner packs actual received
raw events from the two prior independent native transport receipts, never
substituting regenerated expected producer traffic. Generated producer
files are not used for positive native replay and are removed before
build. The runner independently checks the original data, expected
physical bytes, every stored proof-stage/manifest/checkpoint/WAL,
complete typed cross-links, restart and inverse. Use `KEEP_WORKSPACE=1`
or `OUTPUT_RECEIPT=/path/to/result.json` for a private saved test result.

CLI (explicit private lab paths):
```text
archive-complete run PROOF_PREFIX STATE_PREFIX SOURCE PLAN LOCAL ORDINARY_TRANSCRIPT --archive-skip-pow-only STAGE1 STAGE2 STAGE3
archive-complete status-high PROOF_PREFIX STATE_PREFIX SOURCE PLAN LOCAL ORDINARY_TRANSCRIPT --archive-skip-pow-only
archive-complete inverse PROOF_PREFIX STATE_PREFIX SOURCE PLAN LOCAL ORDINARY_TRANSCRIPT --archive-skip-pow-only
archive-complete status-inverse PROOF_PREFIX STATE_PREFIX SOURCE PLAN LOCAL ORDINARY_TRANSCRIPT --archive-skip-pow-only
```

`run` advances exact already-recorded proof stages or resumes the
exact observed durable prefix, validates the full typed archival join,
then seed/advances archival state. Same completed generation is
idempotent, but a stale forward plan cannot replace a later inverse.
No live connection, mining, signing, funds or current-network database.

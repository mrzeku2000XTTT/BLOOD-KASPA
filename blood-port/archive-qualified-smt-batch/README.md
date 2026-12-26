# Qualified archived state → actual incremental SMT batch

Additive source-only composition of the frozen archive-processed-virtual-commit
and smt-incremental-batch packages. Unlike the previous virtual-commit intent
report, this package carries actual calculated branch payloads, lane tips,
score index contents, and separately reconstructed block metadata in an
opaque immutable byte-batch plan. Neither earlier package is altered.

## Authority and prerequisites

The same-owner API kaspa.archive_virtual_selection.prepare_qualified_smt
requires the earlier opaque NarrowVirtual, Qualified and VirtualCommit.
These are reauthenticated from original source bytes in the same owner and
bind the original seven body records (4,041 bytes), complete canonical
header context, actual root snapshots and existing relative-chain inverse
and forward witnesses. The separately supplied SmtClaim is only a comparison
target, never authority. Its eight fields (IDs, SMT roots, sequence
commitments) are matched against the existing authenticated predecessor
and actual regenerated transition. Malformed widths, stale source pins,
wrong roots/sequences and cross-state IDs fail before any plan is returned.

1. Rebind exact original selected parent655, qualified657 and actual
   canonical child660. Sibling656 shares the past root and sequence of
   655, but its distinct hash cannot replace the selected parent.
2. Recheck earlier opaque qualification (UTXO state, sequence, reward,
   coinbase, pruning sample, first parent, own spends) and rederive actual
   accepted activity sources from its ChildProof. Recompute the full
   active-lane transition with original KIP-21 sequence rules, require
   the canonical block657 sequence commitment, and compare the full
   regenerated lane branch against the sealed Processed branch including
   lane IDs, keys, tips, last-blue scores, root and sequence.
3. Build actual original incremental SMT changes from the complete
   preceding lane map and resulting active records with
   kaspa.smt_incremental.from_transition. Match accepted activity receipt
   lane keys and newly derived tips bidirectionally against the generated
   lane-version updates. Construct the separate metadata row from the
   actual activity payload/context digest, active lane count and actual
   inactivity shortcut block. Recheck every batch byte-stream digest,
   count, byte length, branch depth and source fields against the previous
   compiled-original differential.
4. Recompute one actual canonical child660 acceptance from qualified657's
   root-bound state and own body; compare root, digest, count, accepted
   transaction count, fees, masses, DAA, bits and score against the sealed
   singleton virtual projection. Recompute its KIP-21 transition and
   exact second SMT build using step 3's output. Native acceptance here
   uses the earlier seven original bodies; it is not a repetition of the
   full 660-body or 5,000-row archive replay.

The child660 batch is versioned by its actual canonical child block hash.
The earlier virtual projection predicts the same state/sequence as
children660/661, but the virtual placeholder is never stored as a block
version. QualifiedSmtPlan is distinct from the frozen earlier VirtualCommit:
only the new plan has computed physical-format bytes. Neither grants a
current commit.

## Actual native byte verification

|Actual row|Before lanes root|After lanes root|Exact original byte-stream SHA256|
|--|--|--|--|
|657|bc3a2246a808af6d78e91ed42bf50b3a3117763b388804ef349334ade1482a26|b963d8049ba93c489f17c76c9f90bafb4b68920edb06c474f2b5805296e91d43|3ed69dce9f9aa83d8b5f790b9b2826633472fd4c3e3c72345ee248513735877e|
|660|b963d8049ba93c489f17c76c9f90bafb4b68920edb06c474f2b5805296e91d43|fb06dd6f4daee7d95475438565918503831570d8a3c633ae18eadea7f814669a|79b987d81f38001901e7abac7f22c84806d0fc934b7429448dff7645e43def24|

Actual row657 has 1,096 UTXOs, five accepted ordinary transactions plus
selected source coinbase (six activity entries), sequence
9c613a3909b872cfc1cbda8b02093caeff023ae34088044d4d8373f6cf3d9fe1.
Actual row660 has 1,102 UTXOs, one accepted ordinary transaction plus
selected source coinbase (two activity entries), sequence
794e4492bddd0f2f3b057ea44ae8d5a9049f863444a0242b8cc49df50a27984e.
Each native build produces six branch versions (prefix71), two lane
versions (prefix73), one LeafUpdate score record (prefix74), and one
explicit metadata (prefix76), 10 exact records and 1,290 bytes per framed
byte-stream.

The earlier independent original reference executed
crypto/smt/src/tree.rs::compute_root_update,
consensus/smt-store/src/processor.rs::{SmtProcessor::build,SmtBuild::flush},
with original format from consensus/smt-store/src/keys.rs and metadata
fixed-layout fields from consensus/src/model/stores/smt_metadata.rs.
This composition pins those prior verified outputs and compares fresh
native inputs/output. It does not recompile the exact same source method
differential. Reference bytes are canonical in-memory recorder outputs,
not a historical RocksDB capture.

External privacy checks prevent mutation/read of private plan state
except intended immutable-copy reports and rows. Negative native checks
include nine malformed/wrong-source/root/identity/sequence cases,
including actual equal-state sibling656 substitution and wrong child
lane root. request_qualified_smt_write refuses. The package adds no
physical storage writer or cache/version history adapter, no active or
current status, and no network. The original Custom450 historical source
explicitly skips proof-of-work, so it is not current admission, finality
or sync authority.

## Reproduce

Use Blood 0.0.22 with the native Clang toolchain. Supply exact source-only
regenerated archive anchor fixture directory as described in the earlier
archive-utxo-relative-anchor README. The harness regenerates the exact
narrow body witness and stages both frozen parents from checked source.

    python3 verify.py --anchors /path/to/generated/anchor-fixtures --blood /path/to/blood --receipt /tmp/qualified-smt-verify.json

verify.py preserves source checksums by default; STAGED-SHA256.txt includes
the exact staged production and test files. Read VERIFICATION.json for
completed native/VM results.

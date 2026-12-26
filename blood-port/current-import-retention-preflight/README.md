# Current import retention preflight: separate old archival and current candidate receipts

This cap-free Blood package is a **receipt-level, fail-closed** boundary
between known archival rollback retention and proposed ordinary current
pruning import. It is not a current node state importer, physical store
reader, actual GC action, or authority issuer. It consumes an observed old
marker, independently expected old generation/proof/candidate identities,
an independently expected current observation receipt, and claimed artifact
inventory. Even when all exact source receipt comparisons succeed, the
current importer receives **no write, state activation, or deletion permit**.

The original Rusty Kaspa v2.3.0 reference
`consensus/src/pipeline/virtual_processor/processor.rs` functions
`import_pruning_point_utxo_set` and `commit_virtual_state` establish the
importance of point identity, multiset/header root, validation of the
pruning point's own transactions, and the actual virtual state/selected
chain commit. The original import sets UTXO position and copies into
virtual's UTXO store before full point self-transaction validation; failure
can require DB reset. This bounded Blood preflight is intentionally more
conservative: do not disturb a prior generation or its rollback references
before independent authentic current predecessor/pruning state authority
and a separately verified durable publication mechanism exist. It does not
attempt to emulate Rust's original RocksDB physical layout.

## Inputs and exact source profiles

`preflight(marker, expected_old, archive_candidate, old_proof, current,
expected_current, observed) -> Result<Review,Error>` takes:

- the exact 620-byte original archive KBDVCOM1 marker, including self-hash;
  exact whole-marker SHA256, generation and parent marker are bound to the
  three earlier independently generated and actually native-verified
  archive receipt identities (211, 320, inverse211);
- independently expected archive proof and candidate identities, also
  committed in that marker. Neither a same-root inverse nor the current
  candidate generation can substitute for these identities;
- a typed `Candidate` source claim and independently expected
  SHA256(KBIRCN01 canonical claim). The three supported prior observed
  profiles are exact TN10 source24/49 evidence, source32/64 evidence and
  final source32/78 compact evidence. The latter has the same source and
  target as source32/64 but different evidence generation, catalogue,
  compact digest, prior receipt and trusted-window-cover receipt. No
  arbitrary self-recomputed claim pin is accepted. Claims match prior
  independently verified observations, not current consensus status;
- an unordered bounded sequence of up to 203 artifact claims
  (role-directory code, basename, length, SHA256). The complete protected
  union of archived original generation references must be present,
  including all historical state/shard/map/meta/body/accepted references.
  Known immediately adjacent unpublished stage objects may be present
  but are **never** authorized for deletion by this gate. Unknown,
  nonadjacent future, corrupt, duplicate, missing and oversized claims
  fail closed.

All expected reference masks come directly from the independently
verified previously emitted combined-generation GC ledger. The generator
checks its domain-separated SHA256 against the prior receipt, checks all
203 role/name/digest pairs against the combined native final-file hashes,
and verifies the historical physical-GC receipt reports protected rollback
refs unchanged. It also reads exact current preflight and compact
trusted-cover provenance receipts. Only prior emitted source JSON is
read; no raw captures, chain/body archive, current DB, original store,
physical GC, network or full replay is involved in this new package.
Fixture marker bytes are reconstructed in Blood from the report's
individual public metadata fields, rather than stored as an opaque raw
blob. The generator's source-ledger pins and independent nine review pins
are frozen.

| Old archived revision | row | All protected immutable references | Adjacent unpublished max |
|---:|---:|---:|---:|
| 0 | 211 | 82 | 69 |
| 1 | 320 | 151 | 52 |
| 2 | inverse211 | 203 | 0 |

## Read-only lifecycle

The sealed `Review` carries canonical expected/current candidate identity,
exact old marker, inventory digest and domain-separated review pin.
`report` exposes only read-only diagnostic claims. `recheck` repeats
the full comparison and rejects any old marker/current observation or
inventory change; different input array ordering does not alter the
canonical inventory pin. A collector must redo review after an independent
GC operation changes inventory rather than reuse a stale review.

`authorize_current_import(review)` always returns
`MissingCurrentPredecessorAuthority`; the private `CurrentImportPermit`
has no constructor. `authorize_discard(review,artifact)` returns
`ProtectedRollback` for any protected reference (including a prior
published revision no longer active), `ArchiveScope` for a present
adjacent-stage artifact, `UnknownArtifact` or `CorruptArtifact` for
other claims. Only the separately verified existing physical archival GC
can make its own deletion plan on private test copies.

This package checks source receipts and caller's supplied claims,
not actual filesystem state. No report may be interpreted as a physical
reopen, verified present body bytes or an authenticated current block.
Production integration would still need a real current authority,
native verified current store, serialization and atomic fresh commit
under a real single writer/locking mechanism, with fresh old-marker and
physical-reference checks. The original archival/recorded candidate
sources, pointer and protected generations must remain intact.

## Reproduce

Using the verified Blood 0.0.22 binary and working native compilation
toolchain, run `BLOOD=/path/blood ./test.sh NEW_SCRATCH`. The script uses
only the eight pinned prior emitted receipts and five staged Blood files,
checks source regeneration, check/lint, VM/native tests, and eight
external compiler privacy denials. No network or filesystem permissions
are available to the Blood package. See VERIFICATION.json for actual run.

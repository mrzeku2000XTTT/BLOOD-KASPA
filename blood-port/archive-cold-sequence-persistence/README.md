# Actual cold body+sequence SMT candidate and canonical archive persistence bind

An additive guarded integration with the prior existing archival atomic
writer. The previous native body/state/sequence preflight already
authenticates the two real historical children 660 and 661. This package
retains its actual native sequence branch/receipt in a private staged
source extension, builds their real physical-format SMT candidate rows
through the existing incremental engine, and **does not create a second
writer**.

review_sequence_smt_candidate authenticates original header identity,
body Merkle identity, actual computed root/state digest/count, sequence
commitment, and selected prior branch of the opaque native body+sequence
proof against the exact original source. It uses the actual retained
sequence transition and existing receipt-to-SMT check, deriving the
physical branch versions, lane versions, score index and metadata
through the existing native SMT engine. It independently checks the
exact framed row-byte digests and shape. The result retains immutable
actual version identity and a separate copy of rows for review.

The real archival siblings share UTXO/sequence/active lanes root but
have distinct block IDs, own header body Merkle commitments and
versioned keys. Every candidate has 10 rows, 1,290 framed bytes:
- canonical 660: 79b987d81f38001901e7abac7f22c84806d0fc934b7429448dff7645e43def24
- sibling 661: 539b371593a61f2fb2dd34fcf28ea6c38a835f4586765523fbb38147aaab6b77

The first stream is exactly the previously compiled-original SMT
reference. The independent oracle rebuilds the second from the
same canonical lane facts and original physical key layout with the
actual original sibling block ID, rather than retagging an accepted
runtime result. The new native engine must match both streams byte
for byte. A newly compiled Rust reference for 661 is not claimed.

bind_existing_canonical_archive_writer mints the private archival
writer binding only for candidate660: compare the known authentic
body/header ID, state/root/count/sequence, actual predecessor image
and exact 10 versioned rows against the earlier independently verified
opaque ArchiveImagePlan. The existing plan only knows 657->660.
Sibling661 is a verified **read-only** candidate, and is refused by
this canonical binding even though it has the same state and sequence;
the code does not overwrite the canonical identity or fabricate a
661 writer plan. Altered candidate row, version, state or bytes refuse.

persist_bound_canonical_archive requires the actual existing file
to match the sealed prior or exact retry image, then invokes the
unchanged original archive-image writer's stable atomic replacement
and readback. A missing/corrupt/stale prior image is not created or
overwritten. Unknown commit state is reported, not blindly retried.
The candidate's current-authority request always refuses. The writer
is still archive-only and single serialized writer in a trusted
private directory; no production current state/status write is added.

## Actual independent verification

The genuine row657 prior proof and branch are reauthenticated from
original source in a fresh native process. Both actual 660/661 body
signature/state/sequence preflights are executed, not just claimed
root reports, and their actual SMT rows recomputed. A brand-new
private scratch file is initialized by the existing writer at 657,
advanced through the new authentic canonical body+sequence binding,
and retried idempotently. A separate native process reopens canonical660
and reads all ten exact physical keys; every corresponding distinct
sibling661 version key is absent. Final file exactly matches independent
canonical 118,418-byte image:
9b032e3cb7045d10a05fad51069190db6bead0c5e7810ed0ff28f69c269bf46f

Both earlier state images remain byte-identical. Refusal tests include
wrong actual sibling, forged sibling row, altered version key/state,
bad source/receipt, missing prior and corrupt unrelated prior, plus
current authority. This test does not simulate a power loss; it reuses
the prior independently crash-tested archival writer and verifies a
successful isolated atomic commit and cold reopen.

## Reproduce

Use previous archive-cold-body-sequence verified staging work, original
materialized public archive source, Blood0.0.22/LLVM/Clang with Python3
and private Linux user/network/PID namespaces:

    python3 verify.py --prior /path/to/prior-verified-work \
      --work /new/private/test --source /path/to/materialized-source \
      --blood /path/to/blood --receipt /path/to/report.json

The harness copies only checksum-pinned staged input sources and fixture
bytes, not the prior compiled database or physical images. Earlier
source files are not edited, and private receipt retention is done only
in the new staged copy. Original check/lint zero, pure VM/native
candidate-byte controls, fresh sealed writer, authentic bound native
commit and separate cold native reopen passed. No raw original files,
database, compiler or executable are distributed.

Original public Custom450 explicitly skips proof of work. This is a
bounded genuine historical archive physical update in an isolated
scratch file, not synchronized Testnet-10 state, a public connection,
live authority, actual current chain status, or arbitrary sibling
storage adoption. No wallet, keys, mining, funds, signing, or network.

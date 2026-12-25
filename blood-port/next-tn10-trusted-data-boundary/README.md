# Trusted-data producer roster and the current TN10 proof-to-trusted boundary

This isolates the missing producer-side graph/selected-history checks.
It does not replace the previously verified trusted wire decoder, consumer
layout/checkpoint-history validator, proof comparison, or storage journal.
Pinned stable Rusty Kaspa v2.3.0:
2607c4629fe3eddad4e957247c6955358fc96e04.

## Exact producer behavior, real archived graph only

The prior immutable kaspa.archive_authority.VerifiedArchive has already
reconstructed complete original chronological parent relations, exact
GHOSTDAG colors/selected parent/work, declared DAA score and both sampled
caches from canonical independently pinned header bytes. This adapter
accepts **only** the original custom Go-reference Devnet 25- and 221-row
prefix pins (custom 1 BPS, K20, F200, DAA sample2; explicit skip-PoW).
The archived candidate point/retained-tip POV is a bounded producer
projection using actual graph leaves, not a claim about recorded virtual
parents or a genuinely adopted pruning point. No synthetic headers,
metadata roots or live authority are created.

trusted_roster(a, point_id, expected_archive_pin) requires a non-genesis
point whose first direct parent is exactly the recomputed selected parent.
It then computes:

- Exact antipast traversal and anticone BFS from retained graph tips:
  skip the point's whole past, count only the antipast, deduplicate visits,
  and exclude point descendants for anticone-only mode.
- Source required full-body roster = point first, then observed anticone
  sorted by cumulative blue work and exact hash tie-break. This is a
  **body requirement list**; the adapter does not assert it possesses
  or authenticates those bodies.
- Full consecutive merged-set cover for every sampled DAA window; include
  each sampled block's actual selected parent (exclude ORIGIN).
- Original inclusive K+1 selected-parent legacy roster, stopping before
  genesis/ORIGIN as in source; combine with sampled cover.
- Actual minimum cumulative work among initial covered metadata, followed
  by contiguous backward BFS from point and anticone. Existing covered
  rows remain, uncovered rows below the work floor stop traversal;
  new eligible contiguous predecessors are added.
- Omitted header-only selected-chain segment, disjoint from full metadata,
  stopping at the exact strict cutoff against the point's selected-parent
  score with F200, including the break row when applicable. For a shallow
  retained chain, walk to genesis instead.

The returned opaque archive roster exposes membership summary, exact
canonical header rows and their derived context via read-only
roster_header, roster_context and roster_tail_header. Membership sets are
canonicalized by original row (upstream HashMap order is not a wire-order
guarantee); required body order and backward tail order preserve the actual
source order. Every receipt is archive-only and current_trusted_request
rejects it.

## Independent exact compiled reference

The verifier pins original source and archive bytes by SHA-256, reconstructs
the previous independent canonical graph/DAA oracle and confirms its full
record/digest correspondence. It then compiles verbatim the following
official Rust methods in a harness with immutable graph/metadata/window
store doubles (not RocksDB or authenticated consensus):
- TraversalManager::anticone, antipast, and antipast_traversal
  (consensus/src/processes/traversal_manager.rs);
- get_ghostdag_chain_k_depth, calculate_pruning_point_anticone_and_trusted_data
  (consensus/src/processes/pruning_proof/mod.rs);
- consecutive_cover_for_window (consensus/src/processes/window.rs);
- exact SortableBlock ordering and strict seq_commit_within_threshold.

The compiled producer's actual output and helper-derived membership must
match independent Python graph/window traversal, then the actual Blood
opaque archive roster, including all set members, ordered bodies and tail,
min-work floor and exact antipast traversal limit boundary.

| Engine | Actual archive prefix | Projected point | Retained tips | Antipast | Required bodies | DAA cover | K-chain | Closure-added | Final metadata | Tail | Cutoff |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---|
| native | 221 | 206 | 5 | 16 | 7 | 68 | 28 | 135–138 | 77 | 43 | to genesis |
| native | 221 | 220 | 5 | 4 | 5 | 65 | 29 | none | 70 | 43 | row 14 |
| VM | 25 | 18 | 1 | 9 | 5 | 15 | 10 | none | 20 | 0 | to genesis |

Point206 actual body roster: **206, 204, 205, 207, 208, 210, 209**.
This expanded producer candidate is distinct from the separately tested
bounded storage worker's earlier single-body/partial-metadata projection;
neither constitutes a complete current trusted-data wire receipt.

Native full original 221-row graph: two candidate producer rosters tested.
Reduced genuine VM25: one candidate roster. Both actual Blood executions
passed, check/lint clean. Verified exact traversal bounds plus wrong
archive pin, unknown point, genesis/nonqualified point refusals.
The verified output is verification.txt.

## Current TN10 proof-to-trusted-data handoff

current_boundary.blood reuses the earlier opaque actual local genesis
proof and non-genesis canonical slice comparison gate. The requested
candidate point must equal the actual identity from checked canonical
header bytes (slice_identity.blood); wrong substitution refuses.
It never converts a historical archive roster into a current proof.

The test uses the genuine reopened local genesis checkpoint/full 251-level
genesis proof and the actual non-genesis source-bound candidate headers
7/162, level21 only. The prior work comparison boundary refuses incomplete
challenger context; after that handoff, the exact requested current-scope
candidate identity is retained but **250 of 251 proof levels are still
missing**, zero qualify, next_trusted_request=None,
trusted_body_acceptance_allowed=false, history_import_allowed=false.
No advancement, even though each original header's own PoW passed.
This is an actual captured canonical candidate slice, not the adopted
current pruning point.

## Reproduce offline

Requires Blood 0.0.22 with native compiler dependencies, Rust, pinned
official hydrated source and the earlier libnettle fixed-PoW dependency
for the current-scope handoff.

    python3 verify.py --rust-root /path/to/rusty-kaspa-v2.3.0
    python3 verify_current.py --engine native
    python3 verify_current.py --engine vm

The current-boundary verifier pins and reuses the preceding exact local
proof test, adding only assertions and staging the two new source files.
No previous module is edited. Successful current-hand-off receipts and
actual producer receipts are saved separately.

No public peers, live network request, signer, keys, funds, mining,
current proof/UTXO adoption, archive-to-TN10 trust promotion, or remote
state changes. The missing current complete independently authenticated
history and proof still block the real trusted-data/SMT/UTXO pipeline.

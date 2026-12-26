# Incremental active-lane SMT construction and immutable KV batch

This Blood package implements the pinned Kaspa v2.3.0 incremental Suffix-Only Leaf (SLO) sparse Merkle tree, not merely the order in which a virtual processor would write it. It generates actual branch contents, collapsed leaves, forced tombstones, versioned lane records, leaf/structural score-index records, and exact byte-format per-block metadata. The package has no filesystem or network capabilities and does not write a database, a consensus status, a pruning pointer or an active virtual state.

## API and verified semantics

- `from_lanes(score, lanes, expected_root)` reconstructs a complete canonical SLO node map from supplied full lane records; recomputes the domain-separated leaf and root hashes and rejects incorrect roots, duplicate keys, invalid widths or future lane scores. The opaque `Tree` preserves the exact map. This is a computational snapshot of the supplied state, not authority for arbitrary externally supplied lane records.
- `build(tree, blue, block_id, edits, expected_root)` computes the original sorted, last-wins block changes against the immutable prior tree. Branch positions use MSB-first 256-bit masked prefixes, singleton expansion, untouched-sibling reads, exact depth-255 termination, and original promotion tombstones. Updates write the current block blue score; expirations do not write lane-version values. A promotion records its surviving non-touched lane in the structural score index so all written branch paths can be rediscovered for later pruning. An untouched root is unchanged. A stale/invalid block version or over-cap input fails closed.
- `from_transition(tree, blue, block_id, complete_next_lanes, expected_root)` derives the actual necessary edits from two full lane snapshots instead of accepting an asserted diff. It checks unchanged lane scores, requires every inserted or changed record to have the requested block's blue score, derives expirations from the complete next roster, and verifies the resulting roster after the build.
- `next`, `rows`, `changes`, `updated`, `structural`, `max_depth` return immutable-copy diagnostics/byte batches. The old tree is unchanged. `metadata_row` separately encodes the caller's already-derived 72-byte metadata; it does not attest metadata or authorize publication. The format is block hash key prefix 76, payload/context digest, little-endian active lane count, shortcut block hash.
- Each successful build also independently reconstructs the complete new canonical map from the resulting lane roster and compares **both root and stored nodes** before returning a batch. This additional bounded guard is intentionally conservative; an inconsistent incremental result cannot be returned. It is not an optimization claim or an assertion of consensus trust.

Exact original source mapping:

| Blood functionality | pinned original source |
|---|---|
| Node keys, node payload, sorted leaves, immutable lookup | `crypto/smt/src/store.rs` — `BranchKey::new`, `Node::to_bytes`, `SortedLeafUpdates`, `SmtStore` |
| Base hashes, root, branch/sibling and SLO expansion/promotion | `crypto/smt/src/lib.rs` — `hash_node`, `bit_at`, `SmtHasher`; `tree.rs` — `compute_root_update`, `compute_root_update_into`, `compute_subtree`, `expand_singleton`, `record_change`, `read_sibling_result`, `merged_node` |
| Domain-separated lane leaf | `consensus/seq-commit/src/hashing.rs::smt_leaf_hash`, original BLAKE3 hash domains in `crypto/hashes/src/hashers.rs` |
| Block changes, build and branch/lane/structural score flush | `consensus/smt-store/src/processor.rs` — `BlockLaneChanges::{update,expire,to_leaf_updates,flush_lanes,flush_score_index}`, `SmtProcessor::build`, `SmtBuild::flush` |
| Physical format | `consensus/smt-store/src/{keys,reverse_blue_score,branch_version_store,lane_version_store,score_index}.rs`; `database/src/registry.rs`; metadata field order `consensus/src/model/stores/smt_metadata.rs` |

Original physical encoding: branch key prefix 71, depth, 32-byte masked position, reversed blue score big-endian, block hash. Values are internal hash (32B), collapsed lane key + leaf hash (64B), or an empty tombstone. Lane key prefix 73, lane key, reversed score, block hash; value = 32-byte lane tip. Score index prefix 74, reversed score, kind 0/1, block hash; value = maximum changed depth byte and ordered 32-byte lane keys. The score index's structural keys are original expired keys in sorted order followed by deduplicated sorted promoted survivor keys not already in the touched set. These are normal incremental rows, not IBD batched suffix rows.

## Differential evidence

`fixture.py` independently reconstructs the canonical full SLO tree using public Python keyed BLAKE3 fixture code, rehashes original canonical historical headers and body commitments, and derives the genuine selected singleton lane tips for child660. Prior original source receipt for the original archival lane states at sibling656 and block657 is pinned exactly; the distinct canonical selected-parent655 has the same root/sequence context as its sibling656, and is again rebound through its original parent and inactivity shortcut. The actual block657 lane root and sequence commitments match the original source, and the actual child660 lane root and sequence commitment match the independent prior virtual witness (child661's sequence is the same). No historical PoW validation is claimed for Custom450, whose original fixture explicitly skips proof of work. No new full body or UTXO replay is needed.

The compiled original Rust harness runs the original pure tree functions, `SmtProcessor::build`, `SmtBuild::flush`, lane changes and original hash domain macros, using an immutable canonical in-memory reader and byte-format batch recorder. These adapters do **not** instantiate RocksDB, its cache or version history, zerocopy, or serde; physical key/score/metadata serialization is the pinned format implemented in the reference recorder and the independent Python verifier. Hash dependency is a constrained portable single-chunk BLAKE3 adapter reused from the pinned preceding reference and checked against upstream BLAKE3 vectors. Actual original method bodies are extracted, and their exact source/staged hashes are recorded. `verify.py` runs the reference twice and compares exact output, independently verifies every emitted byte-format row against the canonical tree and fixture roster, and compares Blood batches against full SHA-256 byte-stream digests. No source-private paths or binary captures are shipped.

The 17 original steps comprise 16 accepted steps (412 exact physical row-byte comparisons), and one explicitly refused artificial final-bit-collision step (258 original output rows **not** returned by Blood). The two authentic archived steps 655→657→660 construct 20 exact rows total, including six changed branches, two lane versions, one score-index entry and one separately encoded metadata row per block. Exact roots:

- 655 base: `bc3a2246a808af6d78e91ed42bf50b3a3117763b388804ef349334ade1482a26`
- 657: `b963d8049ba93c489f17c76c9f90bafb4b68920edb06c474f2b5805296e91d43`
- 660: `fb06dd6f4daee7d95475438565918503831570d8a3c633ae18eadea7f814669a`

Synthetic tests exercise singleton expansion, root promotion, unchanged sibling promotion indexing, explicit no-op deletion, resurrection/resplit, ordered duplicate updates, deep shared prefixes, all-expired and empty changes. At raw synthetic tree positions differing only in their final bit (not actual 256-bit cryptographic lane-key outputs), the extracted original depth-255 single-side update can drop the other leaf. The extra canonical guard refuses the resulting inconsistent root/map rather than silently returning it or claiming supported collision handling. This is not a demonstrated real-data or network vulnerability. VM split controls rederive the full previous canonical map and verify the same original per-step bytes; full aggregate sequential controls execute natively.

Bounded lab scope: 64 active lanes, 64 input/touched edits, 16,384 branch records, monotonically increasing chain blue score, depth ≤ 255. Full lane roster reconstruction intentionally favors verification over production performance. Different synthetic forks can compute separate immutable builds from a common snapshot; however canonical versioned historical reads/reorg score-index storage and pruning, transactional installation, mutable cache behavior, actual chain admission status, and current TN10 predecessor authority remain unimplemented here. `from_transition` requires a complete roster and at most 64 derived edits (including expirations), not arbitrary partial proof updates.

## Reproduction

Using Blood 0.0.22 and pinned Rust 1.85.1 in a disposable Linux workspace with unshare network namespace support:

```sh
python3 verify.py --blood /path/to/blood --rustc /path/to/rustc --receipt /tmp/smt-verify.json
```

Provide the supported native C/LLVM toolchain through the usual Blood environment. The checked package source and reference ledgers are not rewritten by default. All inputs are public original repository files or prior verified public receipts; no external network, mining, live state or keys. See `VERIFICATION.json` for completed checks, exact input and output pins and scope.

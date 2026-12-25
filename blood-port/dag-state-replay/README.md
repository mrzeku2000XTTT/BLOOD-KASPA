# v0.10 DAG state admission and snapshot replay — offline laboratory

Actual single-block state admission using the v0.9 bounded ordinary level-0 Blood GHOSTDAG implementation. This verifies staged insertion, result stability and a canonical persisted-like byte representation. It is **not** a production database, a real node, Rust's exact on-disk format, a full validator, a pruning implementation or an independently compiled Rust differential run.

## Source provenance and integration

Pinned Rusty Kaspa v2.3.0 commit 2607c4629fe3eddad4e957247c6955358fc96e04. Original design anchors: [header admission and commit](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/header_processor/processor.rs), [dependency handling](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/deps_manager.rs), [GHOSTDAG protocol](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/ghostdag/protocol.rs), [store](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/model/stores/ghostdag.rs), [reference fixture harness](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/testing/integration/src/consensus_integration_tests.rs). Those sources motivate separation of known records, dependencies, immutable prior results, and stage/commit boundaries. This lab defines its own admission statuses and canonical journal; does not claim to implement Rust pipeline scheduling or RocksDB internals exactly.

Existing reviewed sibling blood-port/ghostdag-coloring/coloring.blood is copied **byte-for-byte**, not translated again: coloring_dependency.blood SHA-256 915fceeabe27098dcc8c410c78bc40e552b940fccecb66761dd791a9da5d6d35. Blood standalone package path deps require a common workspace; this package stays separate because the sibling/common root is not to be modified. The fixture generator checks exact source equality. To integrate state APIs into the core-workspace later, depend on its existing kaspa_ghostdag workspace member and use state.blood without the duplicate source copy. See v0.9 coloring README for exact algorithm and limits.

## API and behavior

- initialize(k, genesis_hash, genesis_work) -> Option<DagState>. Single synthetic genesis, valid 32-byte hash, positive 24-byte LE unsigned own work, K ≤1024. No actual header/proof validation. State fields private. Every observation is a copied result, not writable state.
- admit(mut state, hash, own_work_le, parent_hashes) -> Admission. Parent input is flat concatenation of ordered 32-byte hashes. All parents must already exist; missing returns MissingParent(position) and state stays unchanged, caller may retry after parent arrives. No hidden orphan queue.
- Exact hash/work/parent-array record repeated is AlreadyKnown(existing row); same hash with conflicting work or exact declared parent order/content returns ConflictingHash. This is a lab identity contract, not a hash recomputation or a replacement for network header validation. Reversed parent list is a different record even when ancestry would match.
- New record must have nonempty parents and fit the cap of 128 vertices including genesis. Stage independent copies of keys, offsets and edges; call actual existing GHOSTDAG coloring; reject malformed or related/duplicate parent declarations, overflow and other solver refusals without changing original state. Compare every previously stored color record exactly before committing newly computed results. Genesis selected-parent sentinel normalized from underlying finite-table size to stable 65535 so appending a row cannot invalidate old genesis record.
- count, lookup(raw hash), result(row). Stable row IDs for append-only state, local to that arrival order. Selected-parent ordering is by work/hash, independent of local row numbering. The arrival permutation test shows equal semantic selection and colors despite differing local row IDs.
- Costs: the full table is recolored for every new admission, with bounded temporary copy and exact prefix comparison. At most 128 vertices, K ≤1024, parent list <128 hashes. This is a safe small-fixture staging reference, not a scalable incremental reachability/index algorithm. No concurrency; by construction one mutable state owner.

## Canonical snapshot format ("BGDAG010")

No filesystem dependency; snapshot(state) yields bytes, restore(bytes) reconstructs a separate state instance. The caller can save those bytes elsewhere if desired. No native file/DB fsync, crash recovery, authentication, confidentiality or atomic disk-write claim.

All numbers unsigned little-endian, fixed layout:
- 8-byte ASCII BGDAG010, u16 K, u16 row count.
- Each row in admission order: raw hash (32 bytes), own work (24), parent-count u16 then that many u16 prior-row IDs; selected parent u16 (genesis 65535); blue score u64; blue-count u16 then prior-row IDs; red-count u16 then prior-row IDs; cumulative blue work 24.
- Snapshot byte cap 131,072 checked prior to decoding, structural sizes further limited by row and coloring bounds. Reject wrong magic, unsupported count/K, truncation, trailing bytes, unavailable/future row IDs, invalid input keys or reconstructed graph, invalid derived scores/selected parent, or any mismatching coloring witness. Strict canonical fixed-width encoding.
- During restore, all persisted coloring records are treated as untrusted redundant witnesses. Recompute selected/blue/red/score/work from parsed graph and work, compare every row, then construct state. Invalid snapshot never produces partial state. Reopen continuation tests confirm original and restored states produce exactly equal bytes after the same next admission.
- A coherent, adversarial rewrite of inputs and corresponding output witnesses could still satisfy this schema; changing a terminal hash or own work may not change any existing color. This is **not a cryptographically authenticated snapshot**. Production durability/integrity requires validated block/header identity, work derivation, storage transactions/checksums, authenticated commitments or independent chain validation as appropriate, and crash cutpoint tests. Root/state is not a live-chain checkpoint.

## Verified results

Pinned Blood 0.0.22 with verdict cache disabled, native Clang/LLD 19.1.7. **14/14 VM tests and 14/14 native tests passed; typecheck clean; zero lint findings.**

- Six original upstream DAG fixtures, 84 newly admitted non-genesis blocks and six genesis records. Every admission compares selected parent, ordered blue/red lists, score and exact cumulative work; lookup returns actual expected row. 84 exact repeated admissions must be idempotent with identical snapshot bytes. Reopen at midpoint and final in each fixture (12 times), continuing on restored state. Every append validates previous-result prefix invariance. Original files are not modified, and generator prints their SHA-256.
- Correct fixture own work: original Rust TestConsensus short-window difficulty inherits genesis compact bits 486722099 (0x1d02ca33); these DAGs <661 vertices configured minimum adjustment window. Exact Blood BigInt quotient floor(2^256 / ((182835 << 208)+1)) = 1539502703, with independent expected cumulative-work conversion from original score. This is exact for those fixtures, not a general DAA implementation.
- Additional eight tests: missing-parent retry and idempotence/conflict atomicity; invalid/related/duplicate-parent admission atomicity; 192-bit overflow rollback; midpoint-style reopen and continuation; tampered derived score/work, wrong magic/count, truncated/trailing bytes; cap chain restore and rejection of unique admission while exact duplicate stays idempotent; all strict prefixes of a small snapshot reject; sibling arrival-order semantics preserved.
- No upstream executable replay, external network, wallet, keys or funds.

From this directory using the pinned compiler and approved native compiler:

~~~sh
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
python3 tools/generate_fixtures.py --check
DB=$(mktemp -d)
blood --db "$DB" check
blood --db "$DB" test --engine vm
blood --db "$DB" test --engine native
blood --db "$DB" lint
~~~

Next step: scalable transactional storage model + independent Rust comparison, broader header/DAA/PoW and body/UTXO validation, explicit coordinator/scheduler, crash replay and validated snapshot integrity. This state adapter is intentionally bounded and sequential, for verified offline composition only.

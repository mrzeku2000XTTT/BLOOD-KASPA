# Bounded moving-root reachability interval allocation

An actual selected-parent tree allocator with ordinary out-of-space reindexing, moving reindex-root decisions and interval concentration, and both earlier-than-root interval slack reclaim directions. This is a **separate in-memory research package**, not a production reachability store, not a DAG consensus implementation, and not a replacement for the fixed-root DAG/FCS package. It does not implement future-covering sets, block deletion, disk persistence, locks or concurrent mutation.

## Pinned source

Rusty Kaspa v2.3.0, commit 2607c4629fe3eddad4e957247c6955358fc96e04:
- [tree.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/reachability/tree.rs): add_tree_block, find_common_tree_ancestor, find_next_reindex_root, try_advancing_reindex_root. SHA-256 of archived source `1c83c1381b174abab3eee82c5957daba12067aa66d8d10f629499e31786adbfe`.
- [reindex.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/reachability/reindex.rs): count_subtrees, propagate_interval, reindex_intervals, earlier-than-root branch selection, reclaim_interval_before/after, sibling shifts, concentrate_interval, tighten/expand. SHA-256 `21076153f10bb9086acd0ee2e5db3502bb10c39cf89e4682a94f3cb297fa757d`.
- [extensions.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/reachability/extensions.rs): children capacity reserves parent's right endpoint, remaining before and after first/last child. SHA-256 `e2997209f83f5045b3c7d350dee1fdd2ad82bf35517ce34ba98f840321abc030`.
- [interval.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/reachability/interval.rs): inclusive arithmetic, half/exact/exponential partition. SHA-256 `442b8b9daed9a0775a6d04ebfaf59304b11bc4b7486a156f9b9181bba667cc33`.
- [inquirer.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/reachability/inquirer.rs): chain ancestor by interval containment; next child by interval binary search; public hint called by virtual selected parent candidate. SHA-256 `152cf17a07f0d70a46ac444cae262a7e19fdad8963a2748a32bd27d6dffe667b`.
- [tests/mod.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/reachability/tests/mod.rs): TreeBuilder performs insert + hint for each block. Imported original early-block test structure from inquirer.rs, not compiled Rust assertions or production interval endpoints.

## API and scope

- `initialize(interval, depth, slack) -> Option<Tree>`. Origin row 0, active reindex root 0. Local cap 128 total rows, depth 1..128, positive slack and interval capacity <= 2^24, legal nonempty interval with start >0 and end <u64::MAX. Explicit small-lab limits, not protocol constants. `interval.blood` is the prior package's bounded known-working primitives copied with namespace changed, not arbitrary full-u64 float parity.
- `append(mut tree, chosen_parent_row) -> Option<new_row>`. Known topological parent only; appends to parent's stable child order. Reserves parent's unique right endpoint; reallocates nearest ancestor with sufficient capacity if child's available interval is empty, using subtree size and exponential allocation. Counts accumulate backwards in topological order rather than pinned BFS; propagation processes topological order instead of BFS. Given the same tree dependencies, both allocate parent before child.
- `next_root(tree,hint) -> Option<(common_or_current,next)>` follows pinned height-window and reorg hysteresis. If current root is off hinted chain, keep it when hint height is lower or difference <slack. Otherwise start from common ancestor and choose greatest height leaving at least depth below hint. The active root may retreat to a common ancestor with long depth. Unknown hint or no next child (hint==current root) returns None, corresponding to source BadQuery on the unchecked child query. In this bounded model path lookup uses known selected-parent links; on valid trees those agree with pinned interval lookup. Does not independently choose/validate the hint's consensus status.
- `hint(mut tree,hint) -> Option<active_root>` stages the change. Concentration visits each selected-path parent/child pair. Nonchosen siblings before/after chosen child get exactly their subtree sizes from boundaries with slack reserved on both sides; propagate their children. Chosen child receives all remaining interval capacity. On the final root, if new interval does not contain prior interval, narrow by an extra slack at each end before propagation, then assign the full allocation (source optimization). A root retreat to common ancestor can skip concentration.
- Out-of-space earlier-than-root handling: when climbing from new child reaches a node whose parent is a strict chain ancestor of active root, allocate updated subtree size to the exhausted interval (source's intended double capacity). Find side of allocation versus chosen child toward root. Walk toward active root accumulating slack before/after each path node; first sufficient donor shrinks from corresponding boundary. If no earlier donor suffices, reclaim from root itself and budget path slack replenishment. Walk back toward common ancestor, offset intervening sibling intervals, expand exhausted allocation block when reached, and propagate changed subtrees. Both directions implemented and exercised, including shortage/rejection.
- `row_interval`, `row_height`, `count`, `reindex_root`, `stats`, `is_chain_ancestor`, `validate`, `verify_all`. Chain query answers use actual inclusive interval containment; verifier compares to parent-pointer walk for every pair. Children nonempty, strictly nested (parent end reserved), consecutive siblings. No FCS or off-chain DAG ancestry query.
- All modifications happen on cloned bounded state and commit only if interval structure valid; invalid cap, arithmetic, missing path, reallocation exhaustion or malformed lookup rejects without partial mutation. Production root capacity assumptions do not universally hold for these small capacities. This package rejects instead of permitting wrap/underflow or partial persisted state. Lab counters record normal reindex, reclaims before/after chosen path, reclaim events funded by root, non-allocation sibling shift calls, root moves; counters are not upstream consensus fields. O(n²) child scans/staging/verification and no performance or production scalability claim.

## Verification

Blood 0.0.22, native Clang/LLD 19.1.7, clean check and lint. **28/28 VM and 28/28 native tests passed** with no verdict cache. Independent Python oracle builds explicit child lists, recursively computes subtree size and assigns intervals; selects root from explicit chain/height slice, computes donor/walk-back plan, and uses direct path ancestry as verification. The Blood algorithm uses reverse-row accumulation and topological propagation instead. Both implement the pinned math; neither reads expected values as inputs.

- Six original upstream small GHOSTDAG expected-selected-parent fixture schedules (96 rows including origin/genesis); selected parents supplied as historical fixture references. This checks tree allocation and hints, not color computation.
- Original upstream early-block test tree shape (100 rows, row IDs remapped from 1..100, depth 2/slack 5, every insert followed by hint) at bounded 2^24 capacity rather than source maximal interval. This exercises 10 earlier-than-root after-side reclaims funded by root and 10 sibling shifts.
- 19 synthetic cases covering both sides, multi-hop accumulated slack versus root-funded replenishment, reorg hysteresis, retreat to common ancestor, high-u64 absolute coordinates with small capacity, exhaustion without mutation, rejected concentration, row-cap rejection, and seeded irregular trees.
- 1,049 accepted and 3 rejected inserts; 808 accepted and 18 rejected hints (826 direct decision comparisons); 672 exact oracle snapshots totaling 24,835 interval rows and all-pairs containment vs path verification per snapshot. 264 ordinary reallocations, 41 before/92 after reclaims, 70 root-funded reclaims, 83 sibling shifts, 228 root moves. Two additional boundary tests reject invalid parameters, invalid IDs, and hint==root.

No compiled upstream Rust differential run was claimed, and no fully integrated FCS moving-root model, prune/deletion/persistence or real network. Next gates: combine with DAG future coverings and selected parent admission; prove stability through root movement with full DAG ancestry; port removal/pruning and persisted transaction semantics; full production-scale f32/f64 interval arithmetic review against compiled Rust.

Reproduce (existing approved compiler/native toolchain and writable temporary directory):
~~~sh
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
export TMPDIR=/existing/writable/scratch/reachability-root-temp
mkdir -p "$TMPDIR"
python3 tools/generate_vectors.py --check
DB=$(mktemp -d "$TMPDIR/db.XXXXXXXX")
blood --db "$DB" check
blood --db "$DB" test --engine vm --timeout 120
blood --db "$DB" test --engine native --timeout 120
blood --db "$DB" lint
~~~

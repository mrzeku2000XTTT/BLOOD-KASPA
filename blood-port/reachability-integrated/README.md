# Integrated moving-root interval and DAG future-covering reachability

An actual composed bounded, in-memory selected-parent reachability and DAG future-covering-set index. Interval allocation, root concentration, reorg hysteresis and both slack reclaim directions come from the tested moving-root package. DAG admissions and queries now operate on those actual moving intervals, rather than treating the two algorithms as separate proofs. **Not production reachability storage or full Kaspa consensus**: no deletion/pruning, database transactions/locks, durable state, live network, header validation or production-scale arithmetic/throughput claim.

## Pinned source and component derivation

Rusty Kaspa v2.3.0 at commit 2607c4629fe3eddad4e957247c6955358fc96e04:
- [tree.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/reachability/tree.rs): selected-parent tree append and root candidate movement. [reindex.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/reachability/reindex.rs): ordinary reallocation, moving-root concentration and earlier-than-root reclaim.
- [extensions.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/reachability/extensions.rs) and [interval.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/reachability/interval.rs): strict interval containment, children capacity, half and exponential allocation.
- [inquirer.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/reachability/inquirer.rs): add_dag_block/insert_to_future_covering_set, binary_search_descendant, inclusive chain/DAG ancestry, strict chain ancestry, next selected-chain child.
- [test fixtures](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04/testing/integration/testdata): public small GHOSTDAG and historical compressed reachability graphs.

`tree.blood` and `interval.blood` are copied byte-for-byte except namespace from the separately tested `reachability-reindex-root` package. Original source hashes respectively 0694f8d2ab259375dd246b1f9cd56ddd0685a1ec9b1e41d3a23a08b90d0cc816 and 32d0fb104fc42d5190348191b4b53d1b95c7f98abfbda6d36230fbb5cf6e94a6. `dag.blood` integrates the fixed-root reachability package's admission/membership/FCS binary-search semantics with this moving tree. The independent recursive tree oracle copied into `tools/reference_tree.py` has original SHA-256 451ff61023ba3545dbf72123d0454425c7eb56f3b56d2d3a5f20119a02bcdb72; no prior package modified. Local namespace is kaspa.reachabilityintegrated so these components can be compiled separately.

## Supported behavior and invariants

- `dag_initialize(interval,depth,slack)` creates origin 0, root 0, empty covering set. Valid bounded interval capacity 1..2^24, max 128 known rows, depth 1..128, positive slack <=2^24. Exact bounded f32-half and tested f64 exponential partition; not source production maximal-u64 interval equivalence.
- `dag_append(mut index, selected_parent, direct_parent_rows)` requires complete known, distinct parent antichain and supplied selected parent within that list. Unstated, unknown, self/forward, duplicate, related or missing parents reject. No pruning/deletion function is available (not silently approximated), no missing ancestors or partial graph support.
- First append to actual moving interval tree: potentially changes historical intervals due to ordinary reindex or earlier-than-root reclaim. Derive new row's inclusive DAG past by union of direct-parent inclusive pasts. For each member of new row's past excluding selected parent's inclusive past, except new row, insert new item's row ID in that block's future-cover list using source lower-bound search on descendant.end against candidate.start. Search hit rejects inconsistent membership; lists are not rebuilt from expected outputs.
- Preserve previous covering row IDs in their established selected-tree interval order through all reallocations. Verify their nonoverlap, strict separation, membership in input graph future, and non-chain nature. Validate entire interval tree and prove all ancestors of newly admitted row before committing. Historical query equivalence is checked exhaustively by the separate all-pairs verifier at oracle checkpoints; repeated exhaustive scans on every operation exceeded the VM budget for larger prefixes. This lab deliberately carries a quadratic input closure for membership and validation.
- `dag_hint(mut index,hint)` uses the same moving-root threshold/transition and concentration/reclaim observations of the separate tree module. Hints are supplied candidate rows, not validated consensus sink decisions. Historical cover IDs remain unchanged; every actual root move checks the structural and cover-order invariants before committing. The explicit all-pairs verifier checks DAG and chain query answers at replay checkpoints. Unknown hint/no child, unsupported interval capacity or structural inconsistency rejects. Whole operation stages cloned state; no partial mutation on rejection. No lock or actual durable atomicity claim.
- `dag_ancestor` uses inclusive interval containment OR binary search over stored off-chain future-covering list. **No matrix answer fallback.** `dag_chain_ancestor` and `dag_strict_chain_ancestor` use actual interval tests, strict excludes equal row. `dag_next_chain` uses same binary search on ordered direct selected children; invalid/equal/unrelated queries reject. `dag_cover`, `dag_interval`, `dag_height`, `dag_root`, `dag_stats`, `dag_next_root` expose copy-safe snapshots. `dag_validate` checks structure and FCS order. `dag_verify_all` checks actual queries vs pointer walk + input closure. No out-of-range indexing from public malformed identifiers.
- Separate in-memory state, conservative staging and O(n²+) checks are explicit lab tradeoffs.

## Oracle coverage

**26/26 VM, 26/26 native, check clean and zero lint findings.** Final generated fixture source passed deterministic regeneration. Earlier repeated per-operation exhaustive scans produced a VM trap/refusal on four large-prefix tests; explicit checkpoint verification retained all 23 graphs and passed both final engines. No refusal counted as a pass.

Independent recursive Python moving-tree oracle replays selected-tree intervals; DAG oracle separately uses direct parent DFS from each descendant to determine inclusive graph ancestry and explicit selected chains. Future-cover list expectations are minimal roots of off-chain DAG future subforest, sorted by independent interval starts, with no insertion or binary-search routine. Matched exact interval endpoints, ordered future-covering sets and ancestry at midpoint and final for each fixture. Also check every root hint decision/result and operation counters.

- Six original small GHOSTDAG fixture DAGs, 96 rows including origin/genesis, supplied upstream expected selected parents (not GHOSTDAG computation here).
- Six historical compressed attack/no-attack public fixture prefixes (64/96/128 total rows, 576 total), where supplied selected parents follow original isolated reachability DagBuilder's max-height/last-tie test policy, not consensus-selected parents.
- Eleven synthetic DAGs (one explicit both-direction reclaims with off-chain merges, ten deterministic irregular antichain DAGs with mixed hints). All source graph inputs are local archived, public or synthetic.
- 1,003 accepted DAG insertions and 1,003 hint decisions/advances or no-ops across 23 graphs. 46 snapshots, 1,555 exact interval rows, 1,793 ordered FCS entries, **91,835 ordered pairs each** for actual DAG, inclusive/strict chain query comparisons, totaling 275,505 boolean assertions. 166 normal reallocations, 34 earlier-than-root before/67 after reclaims (51 funded by root), 58 sibling shift calls, and 359 root moves. Boundary cases also exercise malformed parents/unknown queries, strict next-chain lookup, FCS preservation through concentration, cap exhaustion, and rollback. At 128 rows, new append rejected without mutation.
- The independent reference reproduces bounded algorithm semantics, not a direct compiled Rust parity run. Larger-scale proof and deletion/prune survivor relation semantics remain future gates.

Reproduce with pinned Blood 0.0.22, native Clang/LLD 19.1.7, independent writable TMPDIR:
~~~sh
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
export TMPDIR=/existing/writable/scratch/reachability-integrated-temp
mkdir -p "$TMPDIR"
PYTHONDONTWRITEBYTECODE=1 python3 tools/generate_vectors.py --check
DB=$(mktemp -d "$TMPDIR/db.XXXXXXXX")
blood --db "$DB" check
blood --db "$DB" test --engine vm --timeout 120
blood --db "$DB" test --engine native --timeout 120
blood --db "$DB" lint
~~~

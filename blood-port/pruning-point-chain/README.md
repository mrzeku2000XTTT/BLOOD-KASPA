# Pruning-point selected-chain and local pointed-history boundary (v0.10 offline lab)

Actual bounded calculation of pruning samples and points on ordinary selected chains, plus the ordered movement list and local header-claim/history boundary checks. It is not pruning proof acceptance, node synchronization, chain deletion, RocksDB durability, or complete consensus. The pruning sample epoch interval (F) is not the live virtual finality reorganization decision.

## Pinned semantics and dependencies

Rusty Kaspa v2.3.0 pin 2607c4629fe3eddad4e957247c6955358fc96e04:
- [consensus/src/processes/pruning.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/pruning.rs): expected_header_pruning_point, is_pruning_sample, next_pruning_points, is_valid_pruning_point, pruning_points_on_path_to_syncer_sink, are_pruning_points_in_valid_chain. These are the exact source anchors implemented as a full-retained local model.
- [PruningProcessor](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/pruning_processor/processor.rs): consumes ordered new pruning points to update history/index/retention state, then advances pruning UTXO snapshot and prunes. None of these disk/deletion operations is implemented here.
- [Pruning proof validation](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/pruning_proof/validate.rs): multi-level proof shape, header validity and work, level-specific GHOSTDAG and reachability, selected tips, defender/challenger comparison with ≥2M thresholds and pruning-period work. This lab **does not** implement or certify MLS proof validity or superiority; the local pointed-history boundary is a different required check and never substitutes for proof verification.

The source's algorithm assumes an available sample store and known chain history. This finite laboratory computes that store in memory from complete selected chains; no pruned headers or imported sample anchors. P and F fixed for each table, not height/epoch-activated parameter histories. The source clamps needed near blockrate changes are explicitly mapped and tested with synthetic score jumps; actual activation semantics remain outside this constant-parameter model.

Actual Blood DAG integration calls the existing v0.10 state and v0.9 coloring. Standalone package copies reviewed dependency code byte-for-byte (local Blood deps require common workspace):
- coloring_dependency.blood SHA-256 915fceeabe27098dcc8c410c78bc40e552b940fccecb66761dd791a9da5d6d35
- dag_state_dependency.blood SHA-256 33e2c47ee0d253c18685b492e6b25acaea64f1dd3e8eb433ef38ea2aa957c8c1
Generator --check verifies exact equality and fixture hashes. No prior package changes. In core-workspace, use pruning.blood against existing kaspa.dagstate member and omit both copies.

## Interface, exact local behavior

- derive(selected, scores, pruning_depth=P, finality_depth=F) -> Option<Table> for synthetic metadata: 1–128 rows, genesis row 0, selected-parent sentinel 65535, genesis score zero, every selected link strictly backward and its parent's blue score strictly lower. Scores may jump and differ between side branches. P and F positive. This does **not** verify synthetic metadata as valid consensus headers. from_dag(state,P,F) instead reads actual computed v0.9 GHOSTDAG selected parent and blue score from verified bounded local state.
- row_reply(table,row) and expected_pov(table,selected_parent,pov_score) produce (pruning_sample, pruning_point); new POV score must exceed its selected parent's. Define epoch = floor(blue_score/F). A row is a sample when its epoch strictly exceeds its selected parent's epoch. Most recent prior sample is selected parent if it crosses the earlier sample's epoch, otherwise parent's recorded sample, with genesis special case. To find point, walk samples from newest toward genesis using pinned check order: genesis; sample reaches requested P depth; if self sample, steps == ceil(P/F) clamp; selected parent's pruning point clamp for monotonicity. Each loop bounded by table size. Genesis sample and point zero. Arithmetic uses guarded subtraction for depth and division/remainder for ceil to avoid adding large u64 near overflow. Valid network parameter ranges still belong in consensus configuration.
- valid_point(table,candidate,tip): mirrors source's simple candidate predicate. Genesis always valid for a known tip; non-genesis requires selected-chain ancestry and P depth. It does not itself require an epoch sample. Distinct from expected point computation because a self sample clamp can temporarily yield a shallower expected point; tests intentionally demonstrate this distinction. Candidate must exist in the complete table (unknown index => None).
- next_points(table,sink,current): source early exit for genesis sink, insufficient depth of global current point or sink expected point no newer than current. Else follow local sample links monotonically from sink expected point back to global current, output points oldest-to-newest excluding current. Extra lab checks require supplied current point to be a sample on sink selected chain; inconsistent history rejects. No actual global store mutation or deletion.
- path_points(table,synced,sink,claimed_pp_by_row) -> Result<Vec<u64>,BoundaryFailure>: verify each forward selected-chain row after synced has the expected header-pruning-point claim, collect consecutive unique claims newest-first. Supplied claims are indices in local complete metadata table; wrong on-chain claim yields WrongHeaderPruningPoint(row). Source also inserts pruning samples while traversing; our table derived all samples independently before comparing claims.
- check_history(table,synced,sink,claims,history_oldest) -> Result<(),BoundaryFailure>: local pointed-history boundary corresponding to are_pruning_points_in_valid_chain. Require well-formed depth-valid sample on sink chain, ordered distinct historical sample rows ending at synced point; all referenced historical point claims checked against full local expectation. Trim future expected queue until synced, compare supplied history backward, queue each prior header's pruning point when not already last, require terminal genesis and no leftover expected claims. Reject missing/wrong/unpointed history and malformed claims. This is an extra complete-retained local check inspired by the pinned import boundary, **not** acceptance of adversarial network proof, trust-anchor replacement, or verification of genuinely missing/pruned history. Production secure proof validation must precede importing untrusted headers/state; no proof bytes consumed by this API and no UTXO download authorized.

Bounds: max 128 rows; no dynamic hidden pool or unbounded ancestry queries. Candidate sample links and selected links strictly decrease, row-by-row table construction linear storage; direct selected-chain traversal and comparisons bounded. Depth values are positive u64; checked subtraction/division handles extreme synthetic values, not production parameter-setting permission. Source hardfork parameter switches, higher-level DAG proof data, archival/retention/pruning safety and actual virtual state certification not implemented.

## Verified evidence

Blood 0.0.22, verdict cache disabled, native Clang/LLD 19.1.7: typecheck passed, **29/29 VM and 29/29 native tests passed**, zero lint findings. Compiler scratch TMPDIR and database are outside package.

- Six original GHOSTDAG JSONs, actual 84 non-genesis admissions plus genesis, four fixed P/F pairs per DAG (6/2, 7/3, 2/2, 10/4). Test key/selected-parent/blue score oracle from unchanged upstream fixture; input own work uses independently computed exact short-window compact bits in v0.9 (all fixtures below 661 window cutoff).
- Sixteen entirely synthetic irregular selected trees and score-jump sequences, varied positive P/F. Python oracle reconstructs selected paths explicitly, enumerates epoch crossings, picks first eligible newest-to-oldest using independent depth/epoch/clamp predicates, and derives chronological movement by direct sample list slicing. It does not follow Blood's computed sample links. 648 sample+point reply comparisons, 897 next-point movement comparisons, and 52 path/history boundary pairs with independent queue/reference results. Source generator reproducibly verifies original fixture SHA256.
- Seven handwritten test groups: fixed linear sample locations; both source self-sample and monotonic point clamps (including expected shallow candidate distinction); branch-selected ancestry; local pointed-history success and missing/wrong/unpointed rejection; bad historic header claim even off the traversed portion; malformed metadata, score increments, zero depths and 128/129 row cap; extreme u64 arithmetic.
- Fixture and model comparison only, not upstream Rust binary differential, complete proof correctness, actual full chain/pruning history replay, performance or live network. No keys, funds, live network or deletion.

Reproduction from package root with pinned Blood and approved native compiler:

~~~sh
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
export TMPDIR=/existing/writable/scratch/pruning-probe-temp
mkdir -p "$TMPDIR"
python3 tools/generate_vectors.py --check
DB=$(mktemp -d "$TMPDIR/db.XXXXXXXX")
blood --db "$DB" check
blood --db "$DB" test --engine vm
blood --db "$DB" test --engine native
blood --db "$DB" lint
~~~

Next: independently compiled Rust parity with larger/pruned selected-chain contexts and activated parameters; verified MLS proof structures, higher-level PoW/work and challenger comparison; authenticated history and coordinated virtual/UTXO pruning state; crash-tested storage/prune boundary. None of these follow automatically from the bounded sample/model checks.

# Bounded virtual selected-chain state and sink search — offline v0.10 lab

A real selected-chain reorganization path, deterministic **bounded offline** sink-search projection, and staged selected-chain index update using the existing Blood DAG admission and GHOSTDAG coloring code. Not complete Rust virtual processing: no calculated UTXO validity, pruning/finality derivation, virtual merged-parent selection, DAA, acceptance data, notification bus, network node or database transaction.

## Pinned source semantics

Rusty Kaspa v2.3.0 pin 2607c4629fe3eddad4e957247c6955358fc96e04:
- [DagTraversalManager::calculate_chain_path](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/traversal_manager.rs): walk old selected chain backward until a common ancestor on the new selected chain. Removed output is backward from old tip, excluding common ancestor; added output is forward from common ancestor, excluding it, toward new tip. Optional limit caps only added output.
- [VirtualProcessor::resolve_virtual, sink_search_algorithm, calculate_utxo_state_relatively, pick_virtual_parents](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/virtual_processor/processor.rs): derive current finality point, filter body tips to the inclusive DAG future of finality, inspect max blue-work/hash frontier candidate, check selected-chain finality, compute relative UTXO state, select candidate only if it is UTXO-valid, or expand direct parents still in finality DAG future and not covered by remaining frontier. Source then picks additional virtual parents with capacity/mergeset/depth constraints and some randomized sampling, computes UTXO differences and commits virtual state, selected chain and acceptance data. This lab **does not implement the latter operations**.
- [GHOSTDAG SortableBlock ordering](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/ghostdag/ordering.rs): numeric 192-bit blue work, hash lexicographic tie-break. Ordering implemented over actual Blood DagState results.

The existing reviewed v0.9 coloring source and v0.10 state source are copied byte-for-byte for standalone compilation; Blood local path deps require common workspace. SHA-256: coloring_dependency.blood = 915fceeabe27098dcc8c410c78bc40e552b940fccecb66761dd791a9da5d6d35; dag_state_dependency.blood = 33e2c47ee0d253c18685b492e6b25acaea64f1dd3e8eb433ef38ea2aa957c8c1. Generator --check verifies equality to original sibling source and original coloring. state_view.blood adds read-only copied hash and parent row accessors in kaspa.dagstate namespace; no previous package edits. For core-workspace integration, depend on existing DAG state/coloring packages and include state_view.blood with DAG state namespace; do not include duplicate vendored copies.

## Interface and exact boundary

All row IDs correspond to an immutable/append-only, ancestor-complete DagState. Bounds inherited from the v0.10 state: at most 128 vertices, K ≤1024, one genesis and positive validated-domain work inputs. Reconstruct immutable ancestry view, selected parent rows and cumulative work; no unbounded graph traversal. Full-view O(n²) space, limited to 128 rows; chain-path walks and frontier linear max scans are intentionally small-graph algorithms. Explicit read-only copies rather than claim production reachability/index efficiency.

- chain_path(state, from, to, limit: Option<u64>) -> Option<ChainPath>. Exact ordered removed/added row paths and explicit common ancestor. For same sink, no removals/additions. Limit can be zero or larger than chain; it caps additions only. Bad indexes reject.
- structural_tips(state) -> Option<Vec<u64>>: graph leaves for fixture projection. **Not Rust's body_tips_store.**
- resolve(state, previous_sink, finality_point, tips, statuses) -> Option<VirtualUpdate> is pure. Caller provides an antichain of candidate tip row IDs (nonempty, unique, unrelated, known), current previous sink, supplied finality row and one status per graph row: 0 pending, 1 already certified, 2 disqualified. Status certificates in tests are explicitly synthetic, not actual consensus facts. A certified row must have certified selected ancestor chain through genesis. Previous and finality must be certified and finality must be on previous's selected chain. Additional lab condition: previous sink must be covered by at least one supplied tip's inclusive past, so a partially omitted frontier cannot silently discard the known prior sink.
- The deterministic frontier search filters tips by supplied-finality DAG ancestry, repeatedly chooses maximum actual cumulative work and raw hash, and checks selected-chain ancestry of finality and status==certified. Pending or disqualified candidates are not accepted and their direct parents are explored subject to finality and frontier dominance. Each row removed at most once, explicit n-step limit. If no eligible result or malformed inputs, None. **"Pending" here only means not yet certified by caller, not a verdict of protocol invalidity.** Unlike real VirtualProcessor, no relative UTXO calculation, no status mutation, no dynamic attempt to validate pending blocks, no actual finality point calculation, no pruning-depth root filtering or random virtual-parent sampling. This is the sink/path portion under an exogenous validated-status model.
- initialize(state, previous_sink) -> Option<VirtualState>; current_sink and selected_chain provide read-only results. advance(mut projection,state,finality,tips,statuses) -> Option<VirtualUpdate> validates prior chain and selected-chain hash identities, computes candidate and path, applies ordered removals/additions to a staged copy and checks exact equality with rebuilt selected chain. Mutation occurs only after all checks. Invalid updates keep prior state. Row identity guard detects accidental reuse with another graph whose chain hash IDs differ; it is not a cryptographic commitment or authentication of arbitrary metadata. Underlying DAG, statuses and chain index remain in memory, not atomic durable RocksDB.

## Verified evidence

Pinned Blood 0.0.22, native Clang/LLD 19.1.7, verdict cache disabled; **13/13 VM and 13/13 native tests passed**, typecheck clean, zero lint findings.

Original corpus: testing/integration/testdata/dags/dag0.json through dag5.json. Generator records SHA-256 of each unchanged original. All 84 non-genesis blocks admitted sequentially through actual v0.10 state. At each prefix, check actual structural tip list against Python, update virtual projection with hypothetical all-certified status, compare total selected chain and reorg ordering; midpoint canonical DAG snapshot restore preserves compatibility with projection. Expected ordering comes from upstream fixture's actual selected-parent/score answers used only as test oracle, never as admission inputs. All fixture blocks inherit pinned constant genesis difficulty as established by v0.9 tests; work exact 1539502703 per admitted blue contribution. This is *not* a statement that those synthetic fixtures contain real UTXO-valid blocks.

Independent expected vectors:
- 84 prefix transitions across original six DAGs; target by expected cumulative work/hash and transformation by independently built genesis-to-tip lists.
- 120 deterministic synthetic certification/finality selections: Python independently enumerates complete inclusive past of supplied tips, filters known certified/selected-chain-finality descendants and takes the max work/hash. This is deliberately not the Blood frontier expansion algorithm. Randomly varied certificates respect selected-chain ancestry, finality point on previous chain, and input-tip permutations.
- 72 sampled exact path vectors with optional addition limits 0/1/3/128 and unbounded, using common prefix of independently reconstructed chains.
- Seven handwritten tests: split order and limit including no-op/ancestor movement; higher pending/disqualified candidate fallback, hash tie; finality in DAG past but not on candidate selected chain; larger-work candidate beating greater score; malformed certificate/related frontier/previous coverage/finality rejection; staged projection rollback on bad input; mismatched graph identities refused.

These are independent fixture and finite model comparisons, not compiled upstream Rust replay, production virtual-state proof, output of actual coin validation, benchmarking or network acceptance. No funds, keys, external sockets or publication.

Reproduce from this package with pinned toolchain and approved native compiler, using scratch TMPDIR (avoid exhausting system /tmp):

~~~sh
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
export TMPDIR=/existing/writable/scratch/path/virtual-probe-temp
mkdir -p "$TMPDIR"
python3 tools/generate_vectors.py --check
DB=$(mktemp -d "$TMPDIR/db.XXXXXXXX")
blood --db "$DB" check
blood --db "$DB" test --engine vm
blood --db "$DB" test --engine native
blood --db "$DB" lint
~~~

Next: actual UTXO validity/relative diff application tied to verified body/acceptance state, independently tested pruning/finality calculation, selected-chain reorg and UTXO batch commit, deterministic recovery and real native transactional persistence, compiled pinned Rust parity on histories. Only then broader virtual-parent selection and test-network compatibility.

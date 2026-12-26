# Nontrivial red merge-depth, finality and virtual-parent filtering

Blood 0.0.22, Rusty Kaspa v2.3.0 pinned commit
`2607c4629fe3eddad4e957247c6955358fc96e04`.
Actual original **public test graph topology**, not current network blocks
or an admitted DAG. No external activity. All reports are offline
diagnostics; no current status, pruning point adoption, wallet or
network permission can be issued here.

## What is implemented

Pinned reference:
- `consensus/src/processes/block_depth.rs::calculate_block_at_depth`
  and `kosherizing_blues`: genesis/origin rules, selected-chain depth
  and strict blue-score cutoff; only blues with merge root on their
  **selected chain** may kosherize a red.
- `consensus/src/pipeline/header_processor/post_pow_validation.rs::check_bounded_merge_depth`:
  direct DAG descendant of the merge root is okay, otherwise red must
  be a DAG ancestor of an eligible kosherizing blue.
- `consensus/src/pipeline/virtual_processor/processor.rs::remove_bounded_merge_breaking_parents`:
  collect every unkosherized violating red, remove **all** virtual parents
  in the inclusive DAG future of any such red while preserving the
  remaining order, then recompute GHOSTDAG exactly once if changed.
- `consensus/src/processes/ghostdag/protocol.rs`,
  `testing/integration/src/consensus_integration_tests.rs::ghostdag_test`
  and `reachability_stretch_test`, original public fixtures below.

`filter.blood` composes the existing checked complete-DAG U192 GHOSTDAG
engine and exact prior contextual depth helpers (no duplicated merge
depth algorithm). Build a bounded 1..1,024 vertex complete modeled
graph using actual input topology and explicit per-block work, K, merge
depth and finality depth, with fixed test genesis as processing point.
The existing engine checks distinct IDs, positive checked wide work,
parent topological order and antichain, and both K-cluster constraints.
Every row obtains selected parent, complete ordered blue/red lists,
cumulative score/work, cached-forward plus independent direct-backwards
depth/finality result. Every red classification must agree with the
existing header bounded-red helper. A nontrivial witness is the first
eligible merge blue on the merge-root selected chain whose DAG past
contains the red; it is a diagnostic witness, not a separate upstream
ordering field.

`filter_virtual_row` takes an original fixture row's exact original
direct-parent list as a **counterfactual virtual candidate**. It applies
the exact pinned virtual filtering rule to these parents and returns
both before and recomputed after color lists, scores/work, roots,
red classifications, selected parent and preserved order. It checks
the selected parent remains in the retained roster. The recomputation
uses the existing actual GHOSTDAG algorithm on the prefix including
that row, not red list surgery or expected-answer substitution. If no
bad red exists, original parents/state remain unchanged. After-filter
classification is reported for verification; the algorithm does not
silently loop a second filtering pass (upstream recomputes once).
No actual previously accepted header or its descendants are rewritten.

`RedModel` stores complete checked modeled graph in private fields.
`red_summary`, `red_row`, `observed_relation` and
`red_filter_pin` expose read-only diagnostic copies. Malformed input
or unknown row/parent refuses. Explicit independent DAG ancestry vs
selected-chain ancestry pair assertions distinguish the two relations.
This is not an incremental pruned reachability index, real virtual
sink election, consensus status oracle, or finality decision on
current network state. A reduced-depth policy may reject an original
fixture row; we continue evaluating the unchanged original graph only
as a counterfactual mathematical test, not pretending those invalid
parents would be admitted under changed rules.

## Exact public source evidence and explicit model policies

1. All six original upstream
   `testing/integration/testdata/dags/dag0.json` … `dag5.json`.
   84 non-genesis + six genesis records, exact original expected
   selected parent, ordered merge blues/reds, blue score all verified.
   Original fixture IDs are zero-padded UTF-8 exactly as the Rust test
   harness. As established by prior `ghostdag-coloring`, expected
   shallow-fixture mainnet own work = floor(2^256/(genesisTarget+1)) =
   1,539,502,703; fixed difficulty window below min. Use the pinned
   Mainnet blockrate 10 × merge-depth duration3600 = 36,000, and
   finality10 × 43,200 = 432,000 (config constants/bps/params). All
   original fixture reds are directly inside genesis-root depth:
   35 reds, no violation. Re-run the **same original graph/colors**
   with explicit reduced diagnostic depths2/4 for genuine nontrivial
   cases: one direct, six kosherized, 28 unkosherized.
   Example dag1 original ordinal14: red4 is not a DAG descendant of
   root8 but blue10 contains red4 in its DAG past and root8 on its
   selected chain. Retain both parents. Original ordinal26 keeps
   kosher reds15/19 and removes parent24, retains [22,25].
   dag4 ordinal9 removes both parents6 and8, retains original parent7.
   Reduced thresholds were not the original upstream test policy.
2. First **512 original rows each** of the two pinned public
   `testing/integration/testdata/reachability/*2^12*…json.gz` graph
   simulation datasets. The upstream reachability test uses numeric
   ID = original string +1 in the last little-endian u64 word; we
   preserve that exact raw hash and antichain topology. These inputs
   do not contain consensus headers, actual difficulty or upstream
   expected GHOSTDAG colors; explicitly model **uniform own work1,
   K18, merge depth128, finality200**, with genesis processing point.
   This is an independent diagnostic application of the current
   algorithms over genuine provided test graph topology, not a
   claimed reproduction of the isolated reachability DagBuilder's
   height-selected parent policy, and not real network blocks.
   Red-bearing graph: 167 red rows, 294 individual reds = 86 direct,
   24 kosher, 184 bad; 253 non-genesis merge roots and 143 non-genesis
   finality points. Actual original ordinal237, red232 is kosherized
   by blue233; root48, unchanged [236,234,233]. Original ordinal269,
   kosher red262 via blue264, bad reds263/266; remove parent266,
   preserve [264,267,268] and selected267, recomputation retains
   just red262. Original ordinal511 root312 / finality212, remove
   parent505 and retain selected508. Non-red dataset: 512 vertices,
   no reds, 381 non-genesis depth roots and310 non-genesis finality
   points, actual original ordinal511 unchanged.

Independent Python integer-bitset oracle enumerates complete ancestor
and future sets, recalculates full affected peer constraints rather
than using Blood's incremental anticone counters, and validates every
small official expected color field. It walks explicit selected
parent pointers from scratch for depths, classifies red witnesses,
filters parents and independently recomputes each chosen candidate.
Full model serialization commits every row's colors, cumulative work,
roots, individual classification and kosher witness. 14 model
policies, 1,204 modeled original graph vertices (small graphs under
two policies + two 512 graphs), 24 specific virtual rows, **10**
actually changed/recomputed and **137 explicit DAG-vs-chain pair
checks**. Original expected small fields counted 84 unique rows
(168 comparisons across two model policies). Exact pins and original
source SHA-256s in `source-receipt.json`.

## Verification

Pinned Blood native LLVM19: zero checker refusals, zero lint findings,
**VM 13/13, native 15/15**, plus 3 independent external package privacy
refusals. VM runs small exact graphs, native also both 512-row original
topologies; all 14 model pins, all 24 virtual row before/after pins
and 137 explicit ancestry comparisons matched independent oracle.
Invalid duplicate/related/absent parents, zero depth, out-of-range
relations and virtual rows refuse. No compiled upstream Rust run is
claimed.

Reproduce `python generate.py --check` then `python run_tests.py vm`
and `python run_tests.py native`, with pinned Blood 0.0.22 and
isolated writable TMPDIR/native LLVM19. `python run_tests.py privacy`
checks explicit external private model fields/helper denials. Stages
exact prior contextual depth/complete GHOSTDAG geometry source, strips
only the old test files in staging (no second original archive replay),
adds these new separate tests. Earlier source files unchanged.

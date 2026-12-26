# Original retention-derived dependency and selected-relative virtual schedule

This is an archive-only source-backed **dependency/control-flow model**,
not a body-request sender, UTXO validator, accepted current predecessor,
actual pruning operation or virtual-state writer. It consumes the frozen
original compact-proof/trusted-cover retention roles and the exact
independently checked canonical original 1200-header GHOSTDAG/pruning
authority. No current proof is present. It adds original body-fetch
selection, exact deterministic pending-task group ordering, and the
selected-relative virtual-state transition control method.

## Retention-derived header geometry and trusted bodies

Each original source role set is re-derived through the previous native
retention contract, paired with exact canonical source header identities
and verified original pointed history. For actual point→high ranges the
modeled beginning geometry comprises the level0 retention affiliation;
the range is reconstructed in original consensus mergeset parent-first
order. Derived candidate rows requiring level0 context reconstruction:

| Original point → high | New geometry candidates | Outside-range direct geometry dependencies |
|---|---:|---:|
|206 → 320|109|0|
|206 → 657|447|0|
|602 → 657|55|0|
|602 → 720|117|0|
|602 → 1052|450|0|

The original source topology and retained-role roster suffice for this
**geometry-only** source model; they do not provide actual accepted header
status, DAA/PMT historic cache or accepted body state. The earlier strict
cold original post-apply contextual test remains blocked at PMT (e.g.
row211 has 7/27 samples); its positives needed a local full original
ancestor complement. No current or live predecessor authority is
inferred here.

The original *intrusive catchup* path populates the possibly-bodyless
anticone via the actual original `DagTraversalManager::anticone` and
appends the new pruning point last. In explicitly modeled missing-trusted
phase, the original result is p206 `[209,210,208,207,205,204,206]` and
p602 `[602]`, distinct from the sorted trusted-cover roster. Ordinary model
scheduling does not begin there until trusted-body prerequisite completion.
This is not a claim the earlier archived proof/trusted receipt actually
missed these bodies or that current catchup is safe. The previous actual
p206 trusted transport had its own seven bodies; this new branch models a
known-header/bodyless transitional path only.

## Original body selection and dependency manager

Compiled original Rust `SyncManager::get_missing_block_body_hashes`
operates on explicit hypothetical status maps over actual complete source
selected parents: forward/backward simultaneous scan for the highest local
body on the chain, then original `antipast_hashes_between`, original
`consensus_ordered_mergeset`, and final HeaderOnly filtering. The new Blood
model matches exact rosters, not just counts.

Examples from the original matrix (not real processed local statuses):

- Fresh after modeled trusted bodies: p206→320 requests109 ordinary IDs,
  p206→657 requests447; p602→657 requests55, p602→1052 requests450.
- Resume source prefix269→320: 51; prefix425→657: 232; prefix663→720: 59;
  prefix820→1052: 233. Modeling a known body's status as Disqualified
  instead of Pending retains the same original schedule, since body
  availability is not UTXO validity. Modeled complete prefix returns zero.
- **Deliberately incoherent body-status gaps:** with an older prefix body
  known and high also modeled Pending but a missing intermediate chain
  body, the original status-only query returns zero. Its documented
  assumption is coherent stored body ancestry. Blood reproduces this
  original *diagnostic* result but refuses the nonmonotone condition:
  zero never grants readiness. A missing header-status dependency also
  refuses before invoking the original `.unwrap()`-requiring query.
- Two missing-trusted cases and two missing-header precondition cases do
  not call original missing-ordinary query; the exact original anticone
  traversal is exercised for all18 source case rosters. Original missing
  body query is exercised in 14 cases (18 minus these four).

The original `BlockTaskDependencyManager` `register`, `try_begin`, and
`end` methods and `TaskQueue` are compiled unchanged. The single-worker
**modeled** deterministic stress sequence registers each nonempty eligible
original ordinary roster in reverse order, then an explicit duplicate
same-hash trusted task (a queue stress input, not actual transport).
`try_begin` defers on the first pending direct parent, `end` drains the
same-hash group before waking dependent tasks. Prior nonexistent-parent
validation remains separate; absence from pending is not proof the parent
is accepted. The numeric callback tokens represent channel identities only;
no real thread scheduling/concurrency or validation is claimed.

Exact original queue trace digests cover 2,111 modeled registrations and
completions, 2,084 deferrals, ten same-hash requeues in ten nonempty source
cases. Blood compares every trace digest; no current transmission is
permitted even when the source model schedule is complete.

## Original selected-relative virtual transition control

The full original `VirtualProcessor::calculate_utxo_state_relatively`
method is independently compiled as written. The in-memory adapters
implement explicit modeled diff-presence and outcome callbacks, not
consensus/UTXO validation. A diff token is the canonical original row
identity and direction, **not a UTXO amount, multiset hash or actual diff**.
The original sample map is rebuilt from exact original pruning manager
methods; the modeled verify callback returns only its explicit injected
result. No actual UTXO multiset, transaction, signing, state acceptance,
acceptance data, SMT or DB commit is performed. The optional SMT build
is None in these control cases.

- Original backward selected-parent traversal reverses stored diffs to a
  split point. Forward traversal requires the latest state/diff point to
  equal each next block's selected parent. With a cached validated diff it
  reuses it; otherwise requests the selected-parent multiset/UTXO view and
  actual validation in the real implementation. Modeled callback success
  advances the model endpoint, not an accepted current sink.
- Known-disqualified target returns the original from before any reorg.
- In p206→320 original source selected path there are41 forward steps;
  first modeled validation failure remains at206 and original disqualified
  propagation covers41. With the first diff marked reusable, 40 modeled
  validation calls remain. p602→720 has40 steps and 40 disqualified on first
  injected failure; 39 remain if first cached diff is available.
- Actual sibling source rows656→657 split at651: reverse diff656 then
  advance selected path655,657. With missing reverse diff the original
  invariant `.unwrap()` panics in the isolated controlled adapter;
  Blood returns the explicit MissingReverseDiff prerequisite (source
  split independently known), never attempts a state write. Model endpoint
  stays at the original from. In all eleven cases `requires_verified_anchor`
  is true and current/state-write flags are false.

These tests supplement the actual earlier full accepted archival state
replay, not replace it with a model. Current authenticated predecessor
state, exact verified diff/root and ordinary context remain prerequisites;
none may be minted from these diagnostics.

## Exact source method mapping

Pinned Rusty Kaspa2.3.0 `2607c4629fe3eddad4e957247c6955358fc96e04`:

- `consensus/src/processes/sync/mod.rs::{get_missing_block_body_hashes,antipast_hashes_between,find_highest_common_chain_block}`: original body selection.
- `consensus/src/model/stores/ghostdag.rs::{consensus_ordered_mergeset,ascending_mergeset_without_selected_parent}`, original `SortableBlock`: merge order.
- `consensus/src/processes/traversal_manager.rs::{anticone,antipast_traversal}` and `consensus/src/consensus/mod.rs` intrusive body-missing-anticone list: original traversal and point-at-end rule.
- `consensus/src/pipeline/deps_manager.rs::{TaskQueue,BlockTaskDependencyManager::{register,try_begin,end},BlockTask}`: original task groups.
- `consensus/src/pipeline/virtual_processor/processor.rs::calculate_utxo_state_relatively`: original complete selected-relative method, not a physical commit.
- `consensus/core/src/blockstatus.rs`: exact status predicates.

The compiler extracts exact selected method bodies. Prior original source
adapter supplies actual original arithmetic, canonical ancestry and
GHOSTDAG context. New adapters supply in-memory original DAG/chain walks,
explicit status maps, numeric callback channels, and modeled diff/root
callbacks. No original decision body is edited. Original result records
repeat byte exactly in private network/PID namespaces. Fresh Blood tests
use same immutable source, exact original result vectors, two independent
compiler privacy denials, clean check/lint, VM source refusal and native
private-network tests.

## Reproduce

With Rust1.85.1/LLVM19.1.7 and Blood0.0.22/Clang19 native offline toolchain:

```
python3 run_reference.py --stage /path/to/reference --rustc /path/to/rustc
python3 generate_blood.py --report /path/to/reference/report.json
python3 verify.py --blood /path/to/blood --rust-stage /path/to/reference --receipt /path/to/receipt.json
```

Optional `--input-dir` reuses exactly pinned original archive/header files.
`RUST-REFERENCE.json` is the actual original result, `VERIFICATION.json`
records the fresh Blood matching tests. All original/previous/generated
source manifests are exact. No actual status, current network or actual
DB state is created or changed.

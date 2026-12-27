# Cold original pruning sample-lineage transition prerequisites

Small additive source-only integration of original
`PruningManager::next_pruning_points` and
`are_pruning_points_in_valid_chain` on the existing physically
authenticated archive point context. Original source:
Rusty Kaspa v2.3.0 2607c4629fe3eddad4e957247c6955358fc96e04,
`consensus/src/processes/pruning.rs`. It composes the previous verified
original pruning authority, cold point eligibility and sealed durable
UTXO/SMT image. No duplicate writer or full corpus replay.

`review_cold_pruning_transition` takes a **modeled old pruning marker
hash** and old/proposed pointed-history lists using exact original
header IDs, not caller-assigned row status. The old marker is never
taken to be a physically observed live pruning pointer. Unknown,
future, non-selected-chain, or non-sampled candidate markers refuse,
even if the nonsampled candidate satisfies the broader depth predicate.
This is crucial at archive row211: it is depth eligible at both
657 and 660, but cannot replace actual sample206.

The earlier authenticated authority derives exact original
`next_points` from the same active sink and old sample. A separate
lineage walk verifies the sample predecessor roster, monotonic
ancestor sequence and exact oldest-to-newest append against that
result. Nonempty advance must terminate at the independently
reconstructed declared source pruning point. Neither the depth
eligibility ceiling nor a supplied target can substitute for it.

Before issuing the opaque diagnostic report, both old and proposed
histories are parsed by exact archived block identity, checked
strictly score-ordered, compared to the independently walked sample
lineages, and separately validated by the previous original
pointed-history validator. The original newest-to-oldest future
point roster is preserved for the old history. In the original
insufficient-distance case (e.g. IBD), the read-only result is
`DepthDeferred`, with no lineage append and no claim of completed
history; the API requires empty histories for that diagnostic.
Already-at-sample case must still have correct source history.

The returned `ColdPruningTransition` is opaque but carries no write
authority. Its report always declares `physical_marker_observed=false`,
`actual_write=false`, and `current_authority=false`.
`request_cold_pruning_write` always refuses.

## Actual original checks

Both physical archive snapshots 657 and 660 are separately reopened.
Each has declared original point206. Independent original public
header evidence yields 34 cases, 17 per image:
- genesis modeled old marker: exact proposed history [0,206], append
  [206], old future roster [206];
- caught-up sample206: same history, empty append;
- two near-sink actual samples402/602: insufficient pruning depth,
  deferred without accepting histories;
- depth-eligible nonsample211, same-score sibling205, wrong proposed
  point, reordered/duplicate histories, absent history, future point,
  and attempts to supply deferred histories are all refused.
Totals: 2 historical advance *reviews*, 2 already-at-sample, 4 depth
deferrals, 26 negative cases. Pure sample lineage checks separately
refuse cycles, unknown nodes, backwards transitions and non-prefix
sample history.

## Reproduce

Use the previous archive-cold-point-eligibility verified work
directory, original materialized public archive source, pinned Rusty
Kaspa source, Blood0.0.22 native LLVM/Clang, Python3 and Linux isolated
user/network/PID namespaces. This harness reuses prior checksum-verified
staged source and fixtures (not prior DB or executable), independently
derives the new sample/history vectors from original archive headers,
and re-executes the sealed writer in a new isolated workspace. A
separate native process performs cold history review and persisted
inputs remain byte-identical.

    python3 verify.py --prior /path/to/prior-verified-work \
      --work /new/private/test --source /path/to/materialized-source \
      --rust /path/to/pinned-rusty-kaspa --blood /path/to/blood \
      --receipt /path/to/report.json

The exact official Rust source is pinned, consulted and integrated
through already verified prior Blood methods; a separate Python
sample-chain oracle reproduces all new cases. No new Rust compilation,
network, current consensus state, wallet, funds, keys, signing or
mining. Original archival Custom450 explicitly skips proof of work.
Source check/lint zero, VM and release native tests passed.

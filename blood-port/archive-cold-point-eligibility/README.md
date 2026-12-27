# Cold original pruning point eligibility and score bracket

A small additive Blood integration of two pinned original Kaspa rules:
`DagTraversalManager::lowest_chain_block_above_or_equal_to_blue_score`
and `PruningManager::is_valid_pruning_point` from Rusty Kaspa v2.3.0
2607c4629fe3eddad4e957247c6955358fc96e04. It binds the rules to real
previously verified physically persisted archive state, instead of a
modeled local tip or arbitrary caller roster. This module does not
duplicate bounded antipast traversal, acceptance sequencing, or selected
map storage.

`open_cold_points` consumes the opaque earlier `ColdTraversalContext`,
which already authenticates the physical UTXO/SMT state and complete
original header context. It cross-checks its selected parent path
against the existing independent archive reachability service.
`archive_lowest_at_score` walks backward along the selected parent
chain exactly as the original: return the lowest block at or above
the requested score. Above the actual tip refuses rather than asserting.
`archive_pruning_bracket` calculates the highest selected-chain block
at/below tip blue score minus P450, carefully resolving an actual score
gap. This identifies a depth-eligibility ceiling, **not** a sampled,
authenticated or adopted pruning point.

`archive_point_eligibility` resolves each queried point by its actual
32-byte original block hash within the physical archive cutoff. The
genesis exception precedes chain/depth evaluation, exactly as original.
Non-genesis must be a selected-chain ancestor; depth comparison is
inclusive. Report whether the separate F200 sampling epoch begins,
without using that as an eligibility condition. A matching score,
header-only future visibility, or same-state sibling cannot replace
the selected ancestry test. Unknown or above-cutoff identity refuses.
`request_eligible_point_adoption` unconditionally refuses.

## Genuine original results

Both physically persisted archive snapshots are independently reopened
in a new process. Active row657 has score657, so P450 threshold207
is exactly original selected row211. At active row660 score658,
threshold208 falls in a genuine selected-chain score gap: row211
score207, its successor row213 score212. The largest eligible point
is still row211. Original declared historical pruning point remains
row206 on both snapshots. Row211 is explicitly **not** a sampling
epoch start. Reporting this distinction must not be confused with a
point advance.

All 1,319 original retained-block identity queries were compared
independently:
- 2 genesis exceptions;
- 136 non-genesis score-depth eligible;
- 874 not on the selected chain (including 524 sharing a selected-chain
  block's blue score);
- 307 on-chain but too recent.

All 1,317 score thresholds from genesis through both actual tips
were also compared independently, in addition to unknown and
future identities, above-tip refusal, and pure boundary controls.

## Reproduce

Generate the prior archive-cold-traversal-preconditions work directory
using its exact harness, then use the same original materialized
archive source, pinned original Rust checkout, Blood0.0.22/Clang,
Python3 and Linux private user/network/PID namespaces. This new
harness stages only the previous exact checksum-verified source and
fixture input already generated. No new full corpus build. It
regenerates the point oracle by binary-searching the actual original
selected chain from source headers. The actual original Rust source
hashes are independently pinned, not newly compiled for this test.

    python3 verify.py --prior /path/to/verified-traversal-work \
      --work /new/private/test --source /path/to/materialized-source \
      --rust /path/to/pinned-rusty-kaspa --blood /path/to/blood \
      --receipt /path/to/result.json

The actual previous sealed writer is re-executed in a private directory
and produces both exact archived images. A fresh native reader queries
both; the files remain byte-identical. Source check and lint zero,
pure score/gap/genesis VM and native, full sealed writer and cold
native tests pass. This is explicitly historical Custom450 skip-PoW
evidence. No actual current block status, live pruning authority,
networking, mining, funds, signing, or point/state writes.

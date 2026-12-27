# Original archival bounded traversal and cold predecessor gate

Adds the original DagTraversalManager antipast/anticone BFS and exact
traversal budget semantics to the previous sealed archived physical state.
This is a consensus precondition diagnostic, not a new proof routine,
selected-chain index reconciliation, or admission/state transition engine.

## Source and algorithm

Pinned official Rusty Kaspa v2.3.0
2607c4629fe3eddad4e957247c6955358fc96e04:
`consensus/src/processes/traversal_manager.rs::antipast_traversal`,
`anticone`, `antipast`; and `processes/pruning.rs::is_valid_pruning_point`.
The exact source method is independently transcribed in Blood and pinned in
the verification receipt. An independent Python set-based implementation
regenerates the expected original traversal order, counts, parent/sample
context and merge-set membership from the genuine archive headers.
This pass does not newly compile the original Rust method.

`open_cold_traversal` requires the existing private
`ArchiveTypedImage` and the exact original 1,200-header source.
It reopens the previously verified archive consensus context,
authenticates the exact active block against the original header and
its persisted, pinned UTXO snapshot digest/count, block UTXO commitment
and sequence identity. The original active header pruning point must be
on its selected chain. A new lightweight bit matrix covers the active
prefix and the following 16 **header-only** rows. Every one of the
674² + 677² ancestor relations across the two tested sealed snapshots
is independently reconstructed from direct parents, and cross-checked
against the previous authenticated original archive authority.

`archive_walk` takes bounded original row IDs, explicit tip ordering,
optional traversal limit, and either Antipast or Anticone. The caller may
only query known rows at/below the actual active image. Unknown, duplicate,
empty or oversized tip sets refuse; the original callers supply unique
tips. Enqueue deduplicates at insertion, traversal stops in inclusive
past(block), counts **only** antipast visits and checks the strict
budget exceeded condition **before** emitting an output. Thus an anticone
of six rows can require hundreds of actual visited antipast blocks.
Traversal output follows original incoming-tips BFS order, not sorting.
`archive_pruning_frontier` supplies the exact original modeled header
tip roster at the persisted active archive row, deterministic rank order.
These are header tips, not a claim of live body statuses.

`archive_candidate_traversal` uses an exact original candidate block ID
from the following 16 header-only rows to check its direct-parent
antipast, sort by original work/hash, and independently match the
canonical mergeset (including selected parent). Checks actual original
pruning sample/header point from the previously authenticated context
and depth P450/selected-chain rule. It then distinguishes:
- `SelectedParentStateMissing`: the exact selected parent is not the
  actual physical archived state (even if its root equals another).
- `MergeSourceStateMissing`: a needed mergeset member is outside the
  active root's DAG past.
- `HeaderPrerequisitesOnly`: the checked archived headers and predecessor
  scope satisfy these specific conditions; body checks/accepted-state
  transition/processing permit are **not** granted.

There is no current status setter or state writer; `request_traversal_current`
unconditionally refuses. The original public Custom450 archive explicitly
skipped proof of work, so this implementation cannot grant actual current
network admission/finality/retention authority.

## Verification and reproduction

Generate COLD_WORK with the earlier exact archive-qualified-smt-cold-proof
harness. Use the genuine pinned archive source, reference Rust checkout,
Blood 0.0.22 native LLVM/Clang and Linux user/network/PID isolation.
Nothing is copied from earlier physical state or compiler DB; only
previous checksum-verified staged source/fixture input is copied.
The earlier sealed archive writer runs freshly inside a new private
workspace and both actual archive images must reproduce their independent
byte hashes. The following separate native process performs traversal/
candidate checks on reopened actual state. All image files stay unchanged.

    python3 verify.py --cold /path/to/COLD_WORK --work /new/private/test \
      --source /path/to/materialized-source \
      --rust /path/to/pinned-rusty-kaspa --blood /path/to/blood \
      --receipt /path/to/report.json

Actual original archive points/contexts:
- 28 exact traversal vectors, each with unrestricted and exact-bound
  replay; strict one-less limit refusal where nonzero. Includes genuine
  selected/forked/reordered-tip paths and both traversal modes.
- From active row657 to original historical pruning point206: six
  anticone outputs and 453 antipast traversal visits (antipast emits all
  453). From active row660: six anticone outputs and 456 antipast visits.
- 32 independently classified actual near-future candidate headers:
  26 selected-parent-state gaps, four missing merge-source states and
  two header-prerequisite-only cases. Exact candidate BFS/mergeset/
  pruning sample/refusal checked, no new candidate body accepted.
- Pure original synthetic BFS and boundary controls in VM and native;
  complete physical sealing/reopen and traversal tests in release native.
  No public connections, live-state reads, funds, mining, signing or keys.

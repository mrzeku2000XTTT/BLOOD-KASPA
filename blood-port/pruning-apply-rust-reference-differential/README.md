# Original Rust retained pruning proof application differential

Exact selected original Rusty Kaspa 2.3.0 apply.rs methods (commit
2607c4629fe3eddad4e957247c6955358fc96e04), together with the original
protocol TrustedDataPackage.build_trusted_subdag. The positive input is
the known complete original Custom450 **skip-PoW** archive. Neither the
isolated Rust semantic adapter nor the Blood structural diagnostic is a
proof adoption or a live consensus/UTXO/state operation.

## Actual original results

Using the already verified original builder and trusted-cover methods,
construct the actual original compact descriptors for p206 and p602,
and original V11-style trusted metadata. For p602, the prior descriptor
sequence goes through p402. The original linker uses the point+anticone
full-entry markers, and the previous actual p206 observed / p602
reconstructed reverse-original-row DAA metadata ordering. The full
original apply_proof, verify_and_build_chain_segment_map and
populate_reachability_and_headers methods execute in a fresh in-memory
semantic store. A header/body marker here is not body validation; the
p206 isolated transport was verified previously, while p602 has no
observed trusted-data delivery.

| Exact original result | p206 | p602 |
|---|---:|---:|
| combined-level reachability rows | 191 | 203 |
| level0 GHOSTDAG rows | 175 | 160 |
| trusted full-metadata rows | 77 | 67 |
| header-only tail | 43 | 44 |
| selected parent chain overrides | 67 | 67 |
| proof-only score/work overrides | 7 | 4 |
| linked missing-parent ORIGIN fallbacks | 4 | 3 |
| proof/trusted level overlap occurrences | 89 | 75 |
| adjacent equal header work pairs in applied level0 | 82 | 69 |
| level0 positions differing from global work/hash order | 2 | 0 |

Original p206 prior Blood seed digest exactly agrees:
09e4e3534bdc3eea88da68f73586dfa1e98a6bee224b512c680bcf354e33bec0.
The new normalized structural digest (includes original actual insertion
order, chosen reachability parents and complete ancestor closures, level0
relations, selected parent, blue/red mergesets, sparse maps and work)
is 70c0a75bae859c86277c0004eba0e054f8ac8826e151e97f9620d4fcd996b621
for p206 and
77f4eb474cbb3c47abf0e9549a93951b486439896b4e15a946042e4d36983829
for p602.

Actual original level0 stable sort uses header blue work **only**,
preserving input order when work ties. In p206 original indices169/170
are rows206,205, whereas global work/hash order would be205,206. The
final retained GHOSTDAG digest is invariant for this specific input;
nevertheless the new replay preserves the actual stable order. Both
original linked metadata and proof-only GHOSTDAG recalculation followed
by canonical score/work override match exactly; original descriptor
remains unmodified and external, and the original callback writes only
the modeled point/tip/virtual/depth metadata in the test store.

**Structural validity is not MLS superiority.** The previously compiled
original comparator rejects compact p402→602; structural execution
at point602 here does not authorize its adoption. No actual snapshot,
UTXO, body, status, physical DB, or live consensus activation occurs.

## Specific fail-closed guards

13 original actual-identity structural/link refusals: missing required
chain member (including **cutoff**), unexpected header-only tail,
missing specified parent in combined-level reachability, canonical
actual future header supplied as trusted, p206 actual anticone header
without full body marker, missing GHOSTDAG in trusted entry, and
selected-parent work not decreasing. Original point206 cutoff row0
appears in 254 levels of its compact proof yet omission from the
trusted-header map is rejected. Point602 cutoff401 is absent from all
compact proof levels. Therefore proof membership **cannot substitute
for trusted-chain membership**.

Three deliberately synthetic original upstream test topologies also
exercise cross-level ancestor in a level0 direct-parent set, duplicate
direct parent, and valid antichain. The lower original apply method's
valid synthetic case uses a header-only point, but the original IBD
flow separately requires the first pruning point entry to have a body.
The new archive-only diagnostic models this upstream body requirement
and refuses missing point/anticone full-entry markers. Real body/status
authority is a separate gate.

The new sealed ArchiveStructure review accepts only same-source
ArchiveDescriptor and TrustedCover, reconstructs exact rosters and
checks cutoff/tail membership with no proof-only substitutions, uses
all-level reachability antichains and original stable level0 ordering,
links raw trusted metadata inside the trusted set, checks selected
parent work, verifies anti-future/full-owner markers, then recomputes
proof-only GHOSTDAG with the existing exact retained GD core. Its
private test helper rejects missing cutoff, unexpected/duplicate tail,
missing anticone or point full entry, duplicate trusted metadata,
and actual original future row211 supplied as trusted. The wrapper
is specifically the verified original reverse-row DAA metadata ordering
model, not arbitrary live received metadata (a future current adapter
must use its actual authenticated received ordering). Current flags
remain false, adoption always refuses.

Fresh Blood native 2/2, VM 1/1, zero lint findings, one external forged
review constructor refused. Native tests compare both complete original
Rust structural digests and recorded level0 ordering, plus seven
negative controls. Repeated original executable outputs byte-identical.

## Exact upstream source / test adapters

- [Original apply.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/pruning_proof/apply.rs)
- [Original protocol trusted set linker](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/p2p/src/convert/model/trusted.rs)
- [Original IBD body/chain-segment stage](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/ibd/flow.rs)

No original selected method bodies modified. Standard-library
test adapters provide bounded known DAG/selected-chain bitset closure,
temporary in-memory relation and GD stores, staged insertion with
single-thread semantic locking and placeholder batch commits (no
persistent RocksDB, transaction atomicity, physical pruning, interval
layout, real status/UTXO/virtual state or network). The original
body-availability test uses explicit modeled marker, not real body
execution. Pinned prior original reference tools supply the actual
compact proof builder, original GHOSTDAG and sampled window calculations,
and original trusted metadata; no full 5,000-body replay.

Blood source is an additive overlay of the existing exact sealed archive
cover/descriptor/retained-GHOSTDAG engine. The isolated test stage
extracts only the byte-exact pinned earlier retained core helper
prefix and uses the previous narrow trusted-cover source pin manifest;
no new production copy of the old GHOSTDAG algorithm and no edits to
earlier packages.

Reproduce in an external writable stage with pinned original upstream
source and exact earlier source/receipt chunks:

    python3 run_reference.py --stage /absolute/path/to/apply-stage --rustc /absolute/path/to/rustc
    python3 generate_blood.py --rust-stage /absolute/path/to/apply-stage --check
    BLOOD=/absolute/path/to/blood python3 run_blood.py --engine vm --rust-stage /absolute/path/to/apply-stage
    BLOOD=/absolute/path/to/blood python3 run_blood.py --engine native --rust-stage /absolute/path/to/apply-stage
    BLOOD=/absolute/path/to/blood python3 run_blood.py --engine privacy --rust-stage /absolute/path/to/apply-stage

Rustc1.85.1/LLVM19.1.7 verified earlier toolchain (RUSTC_BOOTSTRAP=1
for original let-chain/multiple-of features), Blood0.0.22 native
Clang/LLD19.1.7. No Cargo or downloads. Current non-genesis proof, full
processing/retention history/status, UTXO/SMT and admitted ordinary state
remain independently required. No public peers, mining, signing, funds,
or current state writes.

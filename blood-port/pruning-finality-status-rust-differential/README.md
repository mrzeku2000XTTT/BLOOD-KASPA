# Original pruning finality status differential

The original Rusty Kaspa 2.3.0 finality test is **not a UTXO-valid-only
test**, and its last-known pruning point is not inferred merely from
header presence. In the pinned original code, BlockStatus::is_valid()
returns true for every status other than StatusInvalid. Missing entries
are ignored. Thus HeaderOnly, UTXOPendingVerification,
DisqualifiedFromChain, and UTXOValid all count for this specific finality
gate. This must not be interpreted as UTXO validity, status promotion,
or permission to adopt a pruning proof.

This small additive archive-only test compiles the exact original
are_pruning_points_violating_finality and virtual_finality_point methods,
the original BlockStatus enum and is_valid method, and the previous
independently compiled exact original BlockDepthManager implementation.
The previously verified complete original 3,056-row archival
GHOSTDAG/header metadata is re-used from pinned source; the virtual state
is the same explicit singleton-tip model. The local pruning point is the
actual tip header's modeled declaration, not an observed historical
processing database. Status labels are deliberately **modeled** per
scenario, never supplied as actual network or local database status.

## Verified actual identity / explicit modeled status results

20 scenarios: 10 finality violations and 10 nonviolations. First five
exactly agree with the prior archive header-prefix diagnostics; the
additional cases distinguish known status, invalid, missing, and empty.
At original tip1452, modeled processing point1003, the exact original
virtual finality point is row1252 and its double-finality row1051.
The remote list ending actual row1202:

- HeaderOnly, UTXOPendingVerification, DisqualifiedFromChain, UTXOValid:
  last known1202, no violation in this model.
- Missing or Invalid at1202, previous row1003 modeled HeaderOnly:
  last known1003, violation.
- All missing/all invalid/empty: no known point, violation.
- Additional original future row1601 modeled absent is ignored, leaving
 1202, no violation.

Original tip657 gives double-finality257; status HeaderOnly or
Disqualified on actual received point402 yields no violation, but Invalid
there falls back to206 and violates. For tip320, no known status violates,
even when the actual archived genesis row exists.

The low-level original method does not itself verify an incoming list's
chain or status authenticity. Blood's scoped public diagnostic wraps
existing sealed actual original DepthHistory/ProcessingAnchor, rejects
reordered/duplicate/unrecognized pruning identities and modeled nonmissing
status beyond the cutoff, and always refuses status authority. Empty
history is correctly modeled as no known point, never fabricated genesis
status. The output remains explicitly non-authoritative.

Native Blood **2/2** (one control + one original archive fixture checking
all20 compiled-Rust status cases plus three input refusals), VM **1/1**,
check/lint0; original Rust result repeated byte exact. All current,
historical runtime status, proof adoption, finality authority and
physical node writes remain unavailable. No current network, signing,
mining, funds, or public peers.

## Original primary source

- [Original pruning finality gate](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/virtual_processor/processor.rs)
- [Original status definition](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/blockstatus.rs)
- [Original block-depth rules](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/block_depth.rs)

This package stages exact earlier pinned contextual Rust adapter/source,
extracts the two original finality methods/status predicate verbatim,
adds explicit in-memory modeled status store and read-only lkg/pruning
point adapters, and compiles with previously verified rustc1.85.1
LLVM19.1.7. Blood0.0.22 native Clang/LLD19.1.7. No new dependency download
or full state/body replay.

    python3 run_reference.py --stage /absolute/path/to/status-stage --rustc /absolute/path/to/rustc
    python3 generate_blood.py --rust-stage /absolute/path/to/status-stage --check
    BLOOD=/absolute/path/to/blood python3 run_blood.py --engine vm --rust-stage /absolute/path/to/status-stage
    BLOOD=/absolute/path/to/blood python3 run_blood.py --engine native --rust-stage /absolute/path/to/status-stage

See VERIFICATION.json and prior exact contextual/native source receipts.

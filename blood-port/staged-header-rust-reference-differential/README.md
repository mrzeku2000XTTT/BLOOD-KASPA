# Compiled-original Rust staged header gate differential

This is a focused independent original Rusty Kaspa 2.3.0 differential
against the frozen Blood source-only staged header model. It compiles the
**actual original methods**, not a Python implementation of the same
predicates, against the original Custom450 skip-PoW archive. It then
rechecks a fresh native Blood build on the original Rust results. No
actual runtime status, database write, network admission, or current
staging commitment is issued.

## Original methods and adapters

`run_reference.py` uses the earlier verified original Rust contextual
selector and exact arithmetic/ordering/support bodies. It extracts
these additional methods or original code fragments without changing their
bodies:

- `Consensus::validate_pruning_points` (the complete method);
- `PruningPointManager::{expected_header_pruning_point, is_pruning_sample,
  is_valid_pruning_point, is_pruning_point_in_pruning_depth,
  pruning_points_on_path_to_syncer_sink, are_pruning_points_in_valid_chain}`
  (the exact existing original extraction);
- `DagTraversalManager::{antipast, antipast_traversal}` (complete methods);
- `SortableBlock` ordering (exact existing original extraction) and
  the exact HST update boolean predicate from `commit_header`;
- `IbdFlow::validate_staging_timestamps` (the complete async method);
- the exact post-`sync_headers` tail of `ibd_with_headers_proof`, including
  its two preceding validation calls and final proof-point equality guard.

The adapters in `reference_tail.rs` replace dependency-heavy stores with
in-memory source maps and direct original ancestor/selected-chain walks,
using original canonical header identities, actual declared score/work,
and independently reconstructed original GHOSTDAG inputs. The original
pruning manager rebuilds each sample from those inputs; it does not receive
precomputed expected samples. Original declared pruning references are
checked against every recalculated value. The HST predicate is compiled
verbatim, while the actual write-batch branch is **not** executed or mocked;
its Boolean gives the next HST in the explicitly modeled source replay.
Initial HST=point follows the original `apply_pruning_proof` assignment.
Trusted metadata entries carry no claim of actual status and never update
the modeled HST. The complete source local supplement is independently
required and not portrayed as received peer history.

The original async `validate_staging_timestamps` and unchanged post-sync
tail use a read-only `ConsensusProxy` adapter; methods complete immediately
from the source map. No mock transport, sync, proof verification result,
actual historical status store or physical staged commit is substituted.
The original error enum variants and formatting needed for these selected
methods are narrowly adapted. The original traversal error and log macro
have equivalent local adapters (logging is a no-op). No original pruning
or stage decision body is changed. The original Rust binary is local,
stdlib-only and no sockets, files beyond fixture/receipts, or system DB are
used. The original executable is repeated twice and all semantic output
bytes agree; the observed binary checksum is not required to reproduce
across different compilation paths.

## Verified results

- All **658** actual original hashes independently verified from canonical
  original header preimages; original all-blue selected-parent/merge-set
  and cumulative work/score data verified from the complete topology.
- **657** non-genesis original pruning sample/point pairs recalculated by
  the compiled original methods and byte-compared with native Blood.
  Exact sample digest: `f8e2fb8e2e322199db3225ec75a18165207810facb0066334791d6539e0370b8`.
- **906** exact HST-record transitions across two original source replay
  branches: 453 each (447 modeled ordinary headers, 6 trusted overlaps).
  The actual original `SortableBlock` comparator and selected-chain
  condition yield final HST657 and 321/323 updates respectively; both
  ledger digests match the previous independent Blood source result.
- The original bounded antipast traversal was actually executed on the
  original source DAG, not inferred only from a set cardinality:
  high320 needs338 entries with the unlimited original BFS and original
  bounded BFS returns `ReachedMaxTraversalAllowed(257, 256)`;
  high655 returns `[652,653,654,656,657]` with limit256; high657 returns
  none. These are original-source computations, **not** observed official
  historical peer traffic. Blood's actual previously captured high320
  earlier lab-order header group stays blocked with no full-source status
  granted.
- **11** ordered original stage-gate cases, and **8** original timestamp
  controls. Original complete source655 fails the syncer-sink depth gate
  (448<450) even after HST reaches657 (453). Complete source657 against
  the original archive genesis passes these specified gates (681,115ms);
  against original cutoff206 it fails the timestamp check (484,894ms).
  Wrong/missing/reordered pointed histories and wrong validated proof
  point fail where expected. Additional simultaneous-failure cases
  confirm sink before history, history before timestamp, timestamp before
  point equality. Exact threshold600,000 is accepted, 599,999 is rejected,
  negative and u64-boundary cases are checked. The original low-level
  HST655 partial control fails the first depth gate; Blood's phase-aware
  API deliberately returns `IncompleteRange` **before** that gate; both
  refuse it. Native checks explicitly assert the distinction.

**No full current admission:** source history is complete only because the
original local archival supplement is independently supplied. This does
not authorize the real current Testnet-10 chain, real imported predecessor
status or a current pruning proof. The original Rust adapter does not run
full current consensus, perform a real `commit_header` write or run the
complete IBD networking flow. Both implementations only compare the
specified original stage gates here. The earlier true cold-header
compiled-original differential remains separate; its empty strict
acceptance cannot be turned into a successful stage by this source model.

## Reproduce

With previously provisioned Rust 1.85.1/LLVM19.1.7 and Blood0.0.22 with
Clang/LLD19.1.7, use the existing offline toolchain environment:

```
python3 run_reference.py --stage /path/to/reference-stage --rustc /path/to/rustc
python3 generate_blood.py --report /path/to/reference-stage/report.json
python3 run_blood.py --blood /path/to/blood --rust-stage /path/to/reference-stage --receipt /path/to/receipt.json
```

The latter stages the production source unchanged from the frozen earlier
package, adds two test-only same-namespace files, and checks/testing runs
the exact recorded original result. Optional `--input-dir` reuses the
pinned original archive fixture files instead of regenerating them.
`RUST-REFERENCE.json` has the actual twice-run compiled original output,
exact method/source and result pins. `VERIFICATION.json` records the
fresh Blood test receipts and original result comparisons. The native Blood
run is in a private network/PID namespace. The source/staged manifest
records immutable upstream and earlier verified files. No external network
or live node/data access is required or used.

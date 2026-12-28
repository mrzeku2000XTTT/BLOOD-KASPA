# Full selected-chain forward/reverse WAL bound to existing UTXO generation

Blood 0.0.22, pinned Rusty Kaspa v2.3.0
`2607c4629fe3eddad4e957247c6955358fc96e04`. Original public Custom450
Devnet archival fixture (skip-PoW), SHA-256
`b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`.
**Historical archive only. No current Testnet-10/Mainnet admission, actual
network consensus, production RocksDB formats, active live UTXO, mining,
signing, funds or database import.**

## Why this exists

Pinned `consensus/src/model/stores/selected_chain.rs` writes the
highest numeric index, the complete forward index→hash, and reverse
hash→index in the same database write batch as the relevant state
transition. On a reorg it removes the previous suffix from both maps,
then writes each new suffix member at split_index + i + 1. Earlier Blood
`archive-persistent-chain-index` persisted only the active tip pair
with the full path obtained from an immutable catalogue.
`archive-full-durable-storage` has real 64-partition UTXO WAL
generation recovery and sealed full archive transitions, but no
physical selected-chain forward/reverse map. This extension adds those
two complete maps to **one** existing state generation, not a separate
uncoordinated store or another journal parser.

## Authority and layout

* `stage.py` verifies the exact previous full replay engine source.
  It adds bounded optional extra retained checkpoints to the existing
  replay (at most ten, sorted unique rows 321..5000, prior native
  state/branch caps still enforced). Default replay retains precisely
  the previous roster. It does not change consensus rules, original
  canonical source, PoW measurement, body acceptance, hash/roots or
  sequence calculation; all 5,000 original rows are still replayed.
  A prior full evidence report that demands the exact prior fixed
  retention roster still refuses a differently retained replay.
* `bind_chain(p,row)` accepts the actual opaque
  `kaspa.archive_full.Proof` from full native replay, existing
  `bind_full` for the exact state rows/root/sequence, and walks its
  checked selected-parent path back to exact configured archive genesis.
  For rows >=321 each body-context checked frame is cross-bound to its
  header context. No supplied row list, caller bool, root or bare
  catalogue certificate is accepted instead. Neither a full proof nor
  its path is an authority for current networks.
* A `ChainWitness` seals the complete genesis-to-tip path and both
  canonical maps; keys use the existing strict `kaspa.persist`
  physical formats: prefix20 + LE u64 index → 32-byte block ID;
  prefix21 + 32-byte ID → LE u64 index; prefix22 → LE u64 highest.
  Numeric forward groups cover 40 × 128 indices (actual cap 5,001
  path entries), and group0 also contains highest. Reverse groups
  40..103 use the first hash byte's high six bits. Snapshot decoder's
  canonical ordering and duplicate rejection enforce uniqueness;
  both maps are derived from exactly the same checked path, so
  contiguous 0..highest and one-to-one forward/reverse are required.
* `prepare_chain` requires the exact opaque existing
  `kaspa.full_archive_evidence.Transition` plus two sealed
  `ChainWitness` values and coherent current `ChainActive`.
  It cross-checks exact old/next state receipts, common prefix, removed
  suffix in reverse-tip order and added suffix in common-child order.
  Even equal-root siblings require distinct selected IDs and a new
  global revision. Uses actual existing `prepare_full`: native
  64-partition WAL and independent forward/inverse MuHash.
* Map pages reuse `kaspa.persist.initial/decode/stage`,
  `kaspa.journal.encode_frame/replay`, and the old KBBREDO1 immutable
  snapshot+redo object. Only changed pages get new local revisions,
  unchanged descriptors are retained byte-for-byte. The strict
  before-image and full after-image must match actual predecessor and
  successor proof-derived maps. A changed page's exact canonical
  nonempty diff is recomputed and encoded on load; a fabricated
  equivalent but noncanonical WAL or redundant revision is refused.
* KBCHMAP1 local 5,008-byte joint manifest:
  magic(8), revision(LE8), row(LE8), exact source(32), existing KBBIDX64
  generation(32), typed state digest(32), complete path pin(32), prior
  joint generation(32), highest(LE8), 104 page entries(46 each: LE8
  local revision, LE2 row count, SHA256 exact object, LE4 bytes),
  trailing SHA256 prefix. Path pin is SHA256 of KBCHPATH + LE8 length +
  ordered LE8 original row and 32-byte hash.
* Publication reuses the existing immutable UTXO staging operation
  without publishing its old active pointer. Exact new map pages and
  joint manifest are durably staged and re-read. Both stored UTXO
  generation and both complete map directions are replayed and checked
  **before publishing the single existing `-active.manifest` pointer**
  with joint bytes. There is no separate active map or active UTXO
  pointer. The prior standalone KBBIDX64 pointer parser refuses this
  longer distinct format rather than accepting a second active
  generation. Existing old-format active directories are not migrated
  or overwritten. A caller must use a dedicated private prefix and
  serialized writer. Crash-extended or corrupted objects refuse.
* `reopen_chain` requires corresponding sealed source witness again;
  exact canonical page after-images, immutable manifest hash, actual
  UTXO rows and previous generation state binding all checked.
  `reopen_chain_expected` additionally requires independently retained
  joint pin to detect rollback to valid older same-tip generation.
  Structural reopen without the latest pin is not an anti-rollback
  trust service. `reopen_chain_generation` reads a pinned immutable
  prior generation without activating it. `commit_chain` accepts
  exact before pointer only, or byte-identical after for idempotent retry.
  There is no public API to mint an arbitrary witness/active/plan or
  bypass validated commit. Old immutable objects can remain after an
  interrupted commit; no garbage collection here.

Full physical map getters `chain_hash`, `chain_index`,
`chain_highest` read persisted strict snapshots; reverse lookups also
check forward equality. `chain_path`, `chain_report`,
`chain_plan_ops`, `chain_page_image_pins` are read-only diagnostics.
`chain_restored_rows` invokes the actual native UTXO disk replayer,
not a copy of supplied state.

## Exact independent regression

Sibling `archive-full-selected-chain-regression-oracle` independently
reconstructs all original 803 row roots up to checkpoint 802, actual
selected paths, physical snapshots, redo frames, map pages, UTXO pages,
and both manifest formats. It checks public PR2 fixture facts against
the original source without importing PR2 code. The new engine is not
hardcoded to that route. Actual test route 692→691→695→691→692→802:

* 692/691 siblings have equal UTXO root/count 1,164. Row 692 leaves
  reverse map and index233 becomes 691. UTXO pages unchanged, three
  map pages change, both global manifests still advance.
* 691→695 is the actual direct append, preserves row691 at index233,
  adds row695 at234 with reverse mapping. Four removals / twelve added
  accepted UTXOs (1,172 resulting); 7 changed UTXO partitions
  [19,22,26,28,30,42,44]. Three map ops total: new forward entry,
  reverse entry and highest. The stale direct 692→695 plan refuses
  after committing 691 even though the prior roots match.
* Inverse moves preserve exact bijection and physical identities.
  Row802 contains 268 selected path entries and exercises the
  numeric 255/256 little-endian boundary and third forward page.
* Exact per-page object/revision/count/length and image digests and
  state/joint manifest generation pins are independently supplied by
  the sibling oracle, not native output. Wrong witness, stale prior
  pin, duplicate path ID, wrong WAL removal, corrupted page and
  attempted externally forged capability are explicit refusal tests.

## Custom450 DAA samples

`custom450_daa_history` reads one already sealed `ChainActive` and the
same `kaspa.archive_full.Proof`. It does not take a caller row list.
Genesis comes from the Devnet bootstrap. The pruning point is the tip
header's pruning-point id on that path. Selected-chain samples use the
pinned step `(tip_index - pruning_index) / 3`, minimum 1, over
`(low + step)..=tip`, then the sink. The target is the original
Custom450 1000ms interval. TN10's 100ms target is not accepted here.
The first selected row whose pruning point equals the tip point is the
transition. On the original row802 path that is row658 at index221,
not sibling657. Sinks 691 and 692 share a DAA score and a UTXO root in
the older map test, but each bound history keeps its own timestamp and
refuses the other row. This is skip-PoW archive evidence, not current
TN10 admission.

## Bounded scope

This is full selected-chain persistence within the exact known archival
scope, not virtual-tip election, physical pruning/range delete, current
state adoption, broad concurrent RocksDB compatibility or live node
acceptance. The original transition authority requires materialized
old/new states and a common selected ancestor within its checked
suffix (row321+). Snapshot and WAL row caps (256 / 128 per side) still
apply per page; pathological large reorgs or skewed hash groups may
refuse rather than split into unsafe commits. The tested archive is
bounded and all selected indices start at genesis0. A current pruned
chain with different start-index semantics needs its own genuine
proof and verifier. File sync uses the existing stable-durable
single-writer contract; no real power-loss or concurrent writer test.

Run `python run_tests.py vm|native|privacy` with the pinned compiler,
native LLVM19 toolchain and writable isolated TMPDIR. Native test
performs one full original replay with 3 added retained checkpoints,
then six explicitly historical durable generations. Prior source
files remain byte-identical; every stage occurs in a temporary tree.

The test-only `generate_corpus.py` parses all 5,000 exact preexisting
public fixture function records without executing them (original source
SHA `ddcf81b376629e8eb0b5a37bc4b38a3315f3e2934e7946d00c5328f91264bbf1`).
It emits a temporary compact 5,334,102-byte row corpus SHA
`f7c5bebea0f82986bab2c0e58d370504abcb11e490e93aeed5bd263d25973b73`,
preserving every row's ID, exact header preimage and exact body wire.
The strict test-only Blood reader verifies full size, digest, boundaries
and 5,000 rows; it supplies ordinary source records to the complete
actual Blood replay. It does not issue proof, accept declared root
without validation or omit expensive historical header/body checks.
This avoids embedding all 11.6MB of fixture literal functions into each
native rebuild. No generated raw binary or test filesystem path is
part of public source.

## Verification result

Pinned Blood 0.0.22 native LLVM19: exact checker and lint (zero findings);
VM 2/2; native strict map/WAL primitive tests 2/2 and actual full
integrated archive replay + six joint generations 1/1; external package
privacy denial controls 4/4. The actual native test includes all 5,000
original rows, 49 explicitly retained accepted-past checkpoints, each
expected independent map page descriptor and strict image digest, all
64 actual UTXO generation descriptors, forward and reverse lookups at
every selected path position, state roots/sequence and the joint
generation pin for every transition. Existing prior full proof/engine
source untouched. Actual same-prefix legacy full-state reopen/init/
commit refuse and leave exact pointer bytes unchanged; immutable
legacy generation read remains diagnostic. A separate private prefix
with an intentionally conflicting changed-page object refused to
publish a joint pointer, and cold reread preserved the old typed
generation. An actual modified map page refused; restoring exact bytes
restored the same expected generation. This is controlled staging
failure/reopen, not a claim of SIGKILL or physical power loss. The
opposite format collision (preexisting legacy pointer vs initial new
joint writer) is disjoint by code/format, not separately native-run.

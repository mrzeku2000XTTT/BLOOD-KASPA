# Original trusted/ordinary status and retention contract

This adds a **source-only role and explicit status model**, not a consensus
status issuer, physical pruning engine, or accepted current predecessor.
It complements the previous staged-header gate and compiled-original
post-pruning contextual checks. The original source makes an important
distinction: a retained valid `StatusHeaderOnly` may lack GHOSTDAG and
level-0 relations, while a present proof header may have no BlockStatus
at all. Neither means an authenticated ordinary processing context.

## Real original role sets, not historical database observations

The source is the exact original skip-PoW Custom450 3056-header fixture.
The role builder uses the same actual compact proof descriptors and
previously verified original trusted cover at p206 / relay657 and p602 /
relay1052. The former independently compiled Rust compact builder and
trusted-cover receipts are pinned. The independent fixture reconstructs
all per-level proof rosters from actual root/tip/count and original
canonical parent-level topology; it checks exact row counts and prior
original descriptor/cover identities. Blood reopens the authentic source,
builds the descriptors and cover, and reconstructs its own rosters.
Descriptor continuity does **not** imply compact-proof superiority or
adoption (the original compact p402→602 comparison remains insufficient).

Original pruning `keep_blocks`, `keep_relations` and `keep_headers` rules:

- Keep complete point+anticone block roles.
- Level0 affiliation for point+anticone, DAA/GD metadata, selected-chain
  header segment and proof0.
- Add higher proof levels ascending, plus anticone-root parents at levels
  above each root's measured block level. The exact original
  `parents_at_level` fallback returns genesis for non-genesis headers with
  omitted higher levels. The first/lower affiliation wins.
- Past-pruning-point header-only set excludes the new/current point, as in
  original `past_pruning_points`. The complete canonical selected chain
  yields histories [0] and [0,206,402] respectively.

| Original source role | p206 / 657 | p602 / 1052 |
|---|---:|---:|
| Source rows through relay | 658 | 1,053 |
| Full keep (subset of level0) | 7 | 1 |
| Level0 affiliation including full keep | 188 | 173 |
| Higher-only affiliation | 3 | 30 |
| Past pruning header only, no relation affiliation | 0 | 1 |
| No keep role | 467 | 849 |

The role set is **not** a claim every such row is actually traversed by
pruning. Actual visitation depends on the real retention-period root and
reachability traversal, which are not available in this source model. Tests
explicitly condition on visited and nonvisited for every row. For the
retention matrix all initial storage-presence bits are intentionally set
independently of the six modeled status labels to observe which original
branch would remove a field; this is not claimed as a coherent or observed
database state. Retention
role maps from Blood agree with independently compiled original Rust role
construction and independent source digest in both cases.

## Exact original retention/status distinctions

For a modeled visited row, original pruning evicts both difficulty/PMT
window caches even when that full block is retained. For a non-full-kept
row it removes body and related state data (the model groups UTXO
multiset/diff/acceptance and SMT metadata fields). If the row remains in
`keep_relations`, the original status mutation only assigns HeaderOnly
when an existing status was valid; a missing status remains missing and
Invalid stays Invalid. Affiliation above level0 removes primary GHOSTDAG
and primary relations. If a row has no relation affiliation the original
removes status, GHOSTDAG, reachability, depth and other header-related
metadata; actual past-pruning-point headers and their pruning samples stay.
The model does not issue cache restoration, physical deletion or a current
retention checkpoint.

Concrete **original identities with modeled statuses**, not observed runtime
states:

- p206 higher-level rows1,7,22; p602 higher-only row7. If a prior valid
  status is supplied to the visited model, the result is HeaderOnly with
  header/reachability retained but no primary GHOSTDAG. Exact compiled
  original `validate_block_exists(hash, false)` succeeds, while
  `validate_block_exists(hash, true)` returns MissingData.
- At p602 actual past-pruning row206 has no relation affiliation. A modeled
  visited projection preserves its historical header and sample but removes
  status, primary GHOSTDAG/relations and reachability. Header lookup by
  status returns HeaderNotFound despite a model retained historical header.
- Full-kept actual point206/602 retains body and model status, but both
  window caches are absent if visited. Cache absence is a reconstruction
  obligation, not automatically an invalid header. Complete authenticated
  history is required to rebuild a missing cache, not fabricated flags.

## Trusted → ordinary status control flow

The original methods (compiled unchanged method bodies) distinguish:

1. Known Invalid returns KnownInvalid. Any other known status short-circuits
   header validation, including a prior trusted HeaderOnly submitted again
   as ordinary. Ordinary full-header contexts are not materialized merely
   by seeing that status again. A missing-status ordinary path attempts
   isolation, parent status, GHOSTDAG, pre-/post-PoW; trusted path attempts
   isolation and GD only. A post-PoW failure marks modeled invalid status;
   early errors do not.
2. Header-only or failed header tasks terminate rather than forward the
   body. Body processing starts from HeaderOnly, returns a previously
   known body status unchanged, and rejects KnownInvalid. Ordinary body
   context checks parent-body presence, coinbase and transaction context;
   trusted body context checks coinbase only after body isolation.
   BadMerkleRoot, MissingParents and PrunedBlock body errors are retryable
   (do not mark entire block invalid); other failures mark modeled Invalid.
   Successful body processing gives UTXOPendingVerification, not UTXOValid.
3. Trusted body tasks do not trigger virtual processing. Ordinary successful
   tasks may forward to virtual; forwarding is not virtual/UTXO acceptance.

These are independent of actual historical status. The original compiled
cold post-pruning differential separately shows the real original row211
context has only 7 PMT samples in its retained cold view, not the required
complete history; 109 contextual positives require explicit local original
complement. The present control-flow oracle uses explicitly injected
validation outcomes, including that failure class, rather than simulating
actual DAA/PMT or transactions as verified. The contract returns required
availability lanes and opaque source role evidence only; its `request_current`
always refuses. Caller-modeled `Presence` or `Scenario` may never become
current status authority.

## Actual compiled-original and fresh Blood comparison

- 1,711 source role rows compared against **exact original** initial/level
  affiliation construction and `ParentsManager::parents_at_level`.
- 20,532 modeled retention and availability comparisons (each original row,
  six hypothetical initial statuses × visited/nonvisited). Each separately
  checks status lookup and GHOSTDAG-required lookup; exact digests match.
- 360 modeled dispatch scenarios using actual original header IDs206/211
  and actual direct parents, six possible modeled status labels plus
  explicit failure injection. All outcome/trace records match unchanged
  original `process_header`, `validate_header`, `validate_trusted_header`,
  `check_parents_exist`, `process_body`, `validate_body`, both body-context
  methods and `check_parent_bodies_exist`, plus original task routing
  conditions and `BlockStatus` helpers. The model does not actually execute
  cryptographic/transaction validation or real commit writes. Std-only
  in-memory callback stubs record control-flow decisions for the original
  invocation; body/coinbase/transaction and header validation callbacks
  merely inject the explicit model results. The original parent-body
  method signature is renamed only to instrument invocation. Original
  retention status mutation block is compiled verbatim; remaining storage
  availability effects are modeled bitmasks using the original retention
  branch guards and original delete-status statement. Original
  `validate_block_exists` is compiled unchanged. This is a localized
  method/control-flow differential, not a physical pruning/database run.

Both compiled-original executions repeat exactly in private network/PID
namespaces. Blood test harness uses exact staged prior source graph and new
contract, checks/lints, VM pure dispatch and actual native tests in a
private network/PID namespace, plus two independent compiler privacy
refusals. No earlier production source is altered. Rust emitted only the
three harmless visibility warnings for the local modeled Block adapter;
Blood clean results are in VERIFICATION.json.

## Reproducibility

With previously provisioned Rust1.85.1, LLVM19.1.7 and Blood0.0.22 /
Clang/LLD19.1.7, no external network:

```
python3 run_reference.py --stage /path/to/rust-stage --rustc /path/to/rustc
python3 generate_blood.py --report /path/to/rust-stage/report.json
python3 verify.py --blood /path/to/blood --rust-stage /path/to/rust-stage --receipt /path/to/receipt.json
```

The exact canonical source fixture can be restored from its pinned original
compressed chunks in memory, without changing previous packages. The source
manifest includes the previous original descriptor/trusted/cold-context
receipts. RUST-REFERENCE.json includes the original selected method pins,
actual modeled matrix results and output digests. No binaries or private
runtime state are published.

## Original Rusty Kaspa 2.3.0 mapping

Pinned commit `2607c4629fe3eddad4e957247c6955358fc96e04`:
- `consensus/core/src/blockstatus.rs`: original status predicates.
- `consensus/src/consensus/mod.rs::validate_block_exists`: status vs GD.
- `consensus/src/pipeline/pruning_processor/processor.rs::prune` and `past_pruning_points`: retention roles, conditional deletions and status guards.
- `consensus/src/processes/parents_builder.rs::parents_at_level`: fallback.
- `consensus/src/pipeline/header_processor/processor.rs::{process_header,validate_header,validate_trusted_header,commit_header,commit_trusted_header,queue_block}`: role-specific header dispatch, context storage vs status and handoff.
- `consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs::check_parents_exist`: actual status-based parent existence rule.
- `consensus/src/pipeline/body_processor/{processor.rs,body_validation_in_context.rs}`: body validation dispatch, retryable invalidation, parent-body checking, trusted vs ordinary context.
- `consensus/src/pipeline/deps_manager.rs::BlockTask::{is_trusted,requires_virtual_processing}`: original task kind/forwarding.

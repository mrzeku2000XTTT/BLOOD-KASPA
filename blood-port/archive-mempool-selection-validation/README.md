# Original selection-validation retries after historical reorg

Bounded Blood-native **ID and fee diagnostics** for original Rusty
Kaspa v2.3.0 manager/virtual transaction selection-validation loops.
Not a mining block, not a template job, no header, coinbase, miner
address, proof of work, nonce, network or current admission.

This package is distinct from earlier source-pinned selectors,
controlled weighted sampler, high-priority population-only
revalidation, block-event cache/expiry, original post-validation and
actual accepted-root promotion. It connects the original transaction
selection/validation/refill loop to original manager's unsuccessful
episode removal and rebuild policy. No original current sync or
wallet state is changed.

## Exact bounded scope

- Ready frontier includes independent main-pool roots, excludes
  unconfirmed descendants until their main parent leaves. Uses prior
  original f64 cubed fee/mass ordering, absolute fee and ID tie breaks
  for best-first TakeAll. Prior tests verified normalized mass and
  exact real fees. Explicit selected-sequence order is a control
  supplied for the original SequenceSelector, not production RNG.
- Same original branch threshold: total mass <= capacity selects
  TakeAll, total mass > 4× capacity selects Sequence; intermediate
  MutatingTree is explicitly refused here. Prior standalone weighted
  draw package covers its bounded controlled arithmetic, but no fake
  full selector/retry parity is claimed for that branch.
- Selection uses original lane-count and per-lane gas limits and
  Sequence's mass budget, release/retry semantics. Call one initial
  select batch. Validate every item against explicit control callback
  verdict or actual archive-root context. Rejected IDs removed from
  selected result and reported to selector; accepted IDs and
  corresponding calculated fees kept in exact order. Only while a
  batch has rejections request next batch; stop at first no-rejection
  batch (including empty).
- TakeAll drains once, always reports successful even when all
  selected candidates invalid. It doesn't reconsider lane/gas-skipped
  candidates on refill. Successful Standard selection with some
  invalid candidates returns filtered valid IDs without manager
  evicting rejected pool entries. Same holds when Sequence success
  criterion holds (zero rejected, strictly >80% occupied mass, or
  strictly <20% rejected of supplied sample). The original manager
  invalid-removal branch runs **only** on an unsuccessful Standard
  episode, not on every rejected candidate.
- On unsuccessful Standard: original missing-outpoint error removes
  only one main root, keeping its descendants (and they may become
  ready). Other rule error removes root and all main descendants,
  even high-priority. Rebuild fresh selector from remaining roots.
  Actual original retry uses Standard when attempt number <5,
  Infallible otherwise. Infallible ignores selector-success condition
  and returns only valid IDs, so rejected fifth-attempt candidate
  remains in original local pool projection.
- Control supports max64 typed dependency entries and five attempts
  with explicit sampled tape per attempt and controlled callback
  verdicts. Empty orphan roster required for this selector comparison:
  exact main/orphan cache side effects were separately covered by
  earlier original block-event/post-validation modules. Independent
  unordered original invalid HashMap iteration is normalized to
  stable ID order; test cases do not rely on ambiguous conflicting
  iteration ordering. No production random sampling, real
  asynchronous locking, transaction insertion, active jobs, headers,
  rewards or public network.

review_control_selection_validation accepts a prior sealed Control
LifecycleReview, explicit per-candidate fee/verdict/lane/gas
descriptors, budget and supplied sample tapes. It cannot acquire
archive authority.

review_archived_selection_reorg accepts genuine opaque older
pre-rollback PromotionSession and exact verified rollback
PromotionStep. Independently validates each stale entry against new
actual authenticated root, then separately computes a new candidate
projection from prior rooted archive's reconstituted ready set.
Both are immutable diagnostics. Strong actual signature, maturity,
UTXO, amount/fee and storage/mass checks are distinct from original
selection loop. No re-add is executed; the original accepted-ID
cache's separate re-add eligibility and strict timer were previously
verified in archive-mempool-block-event.

## Original differential verification and actual rooted examples

Pinned original Rust manager get_block_template method and virtual
processor build_block_template method are compiled in a **no-header
diagnostic simulator**. Terminal builder returns an in-memory ID/fee
receipt ONLY: no actual block, coinbase, header, miner data, mining
job, timestamp, payload or hash. Original BlockTemplateBuilder
delegation, original SequenceSelector, TakeAllSelector and lane
policy bodies compiled from exact source with prior actual main
removal helpers. Standalone std fixture supplies the validated result
callback, fixed sample tape, branch threshold, empty fake cache and
local bounded maps; cache-hit/modify behavior not exercised,
production build-from-virtual-state method is never compiled or
invoked. No real consensus/Rust miner/node service executed.
Original Rust and independent Python oracle compare exact batch
order, accepted ID/fee alignment, invalid results, success,
attempt mode, retry removal set, final main and ready frontier.
Blood VM/native also compares missing/other failure roots.

12 cases, 31 exact original Rust/Python output records (19
attempts +12 final states). Ten synthetic controls and two genuine
actual archival selection snapshots. Controls test independent
frontier only, TakeAll invalid filtering without eviction, skipped
lane not reconsidered, Sequence retry on rejection, missing root
noncascade and newly-ready child, invalid root cascade even high,
strict exactly20% unsuccessful vs <20% successful, fifth Infallible
returns filtered result without fifth eviction, and lane/gas
rejection releasing selected resources. Additional native/VM
bounded refusal of unsupported mutating-tree branch.

Actual native verified public archive Custom450 rollback from
row691 DAA690, 1,164 UTXOs to row688 DAA686, 1,158 UTXOs. Prior
rooted original signatures and rank checked on source694 (fee2),
source691 (fee1), source710 (fee2), each normalized mass2036.

At rolled root688, review stale pre-rollback ready snapshot:

- Genuine source710 remains signature-verified and available,
  fee2/mass2036.
- Genuine source694 now has authenticated absence of source689
  output1, so strong context refuses MissingAvailability.
- Genuine source691 original input still rooted but coinbase
  maturity drops from202 to198 below original archive200;
  strong context refuses CoinbaseMaturity (not a claim its
  signature is bad).
- Original TakeAll best-first first batch 710,694,691; only source710
  retained in the ID/fee result, then empty second batch. TakeAll
  returns successful; original manager doesn't evict source694/691
  from stale main. Separate previous high-priority population-only
  revalidation also misses maturity; new full rooted review makes
  the difference inspectable. Stale candidates never become
  authorized outputs.

Reconstituted actual rolled-root ready view independently verifies
original signed 710,689,687,690,688 in original best-first order;
five candidate IDs, summed actual fee7, normalized mass9811,
all genuine verified. Source694 returns to missing orphan and
source691 is rejected in actual rollback proof. This fresh root
fixture is a safe separate review (not original automatically
clearing accepted-ID cache or performing pool writes). Earlier
block-event lifecycle verified actual original source689 re-add
eligibility after controlled cache timer while rollback's real
root remains unchanged.

No new raw capture, no signing, wallets, real funds, current
admission, public peers, network broadcast, PoW, mining job or
new block generation. Only existing public original archive and
synthetic controls. No previous package edits or native binary.

## Reproduce

    python3 blood-port/cli-replay/fetch_public_corpus.py
    bash blood-port/archive-mempool-selection-validation/test.sh

Fresh original method compilation:

    RERUN_RUST=1 RUSTC=/path/to/local/rustc bash blood-port/archive-mempool-selection-validation/test.sh

Blood0.0.22, LLVM/Clang19, Linux unshare, Python3, isolated
Rust1.85.1 with let-chain compatibility. Exact source pins and
independent oracle in selection-oracle.json. Exact staged source
manifest, no external network.

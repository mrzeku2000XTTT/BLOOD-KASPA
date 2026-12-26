# Varying (unsampled) consensus window + network hashes/second arithmetic

Blood0.0.22, Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`. A new pure source package,
not a current-state authority wrapper. The previously ported fixed sampled
DAA/PMT numerical pipelines, work and compact target codecs, current profile
parameters and conditional cache machinery did not expose the original
`WindowType::VaryingWindow` path or its numerical estimate.

## Implementation and source rules

- `reconstruct(records,start,genesis,capacity,daa_full)`: actual uncached
  varying-capacity selected-parent traversal with a min-heap ranked by
  exact 192-bit big-endian work, then raw digest. It uses sample rate **1**,
  and the owner context's ordinary DAA eligibility floor
  `owner.blue_score.saturating_sub(difficulty_window_size * difficulty_sample_rate)`.
  The varying *requested size is not the eligibility threshold*.
  Exclude genesis, stop when the lower-rank selected parent cannot push
  into a full window, or at genesis. Original ORIGIN behavior is special:
  start ORIGIN fails if nonzero capacity, later ORIGIN succeeds only on
  a full window. Actual origin is distinct from missing metadata;
  insufficient missing history never becomes a zero window. Zero
  capacity returns an empty window. No DAA/PMT cache is used.
- The input is caller-supplied complete, verified header/GHOSTDAG metadata
  in topological order. A context supplies the selected parent first, then
  the remaining blues/reds descending by work/hash. Check exact header
  ID/work widths, bounded rows and merge sizes, owner/parent relation,
  sorted/unique merge identities, owner DAA count (selected-parent DAA +
  eligible merge count), and selected-chain termination. The pure engine
  does not independently authenticate canonical header hashes or derive
  GHOSTDAG from arbitrary direct parents. The archive fixtures
  independently derive their selected parents and blue/red populations
  from original direct parents and recompute every blue score/work/DAA.
  Strict malformed-source rejection is additional to the original
  trusted database assumptions, not an alteration of valid results.
- `estimate(records,rows)`: original minimum **1000** window entries
  first, then equal earliest/latest timestamp error. Divide timestamp
  range by 1000 before dividing work range. Subsecond range returns
  zero. Earliest/latest timestamp and min/max cumulative work are
  independent extrema, not the same two blocks. Exact wide integer
  difference and division; Rust's Uint192::as_u64 returns the low limb
  (does not clamp/saturate), which is reproduced. Exposes count/time
  extrema/work delta and exact integer output.
- `rpc_size`: original safe maximum **10,000** unless unsafe RPC,
  then pruning-depth bound regardless of unsafe flag, in that order.
  This local implementation adds an explicit **ResourceLimit** for
  >10,000 even when unsafe upstream requests are allowed. Bounded input
  32,768 records, 2,048 rows per merge, 262,144 processed merge rows.
  `normalize_rpc_start` maps the legacy all-FF 32-byte virtual marker
  to None. No actual RPC server, pruning lock, active virtual status,
  network activity, mining, nonce search, funds or state write.
  To connect to RPC, authenticate genuine local known-hash/header and
  GHOSTDAG existence or active last-known-good virtual context, including
  selected-parent header, under the pruning lock; original consensus
  entrypoint requires these explicitly. Missing predecessor should
  preserve InsufficientWindowData; no guessed current estimate.

Original source:
- [window.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs)
- [difficulty.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/difficulty.rs)
- [consensus API](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/consensus/mod.rs)
- [RPC service](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/rpc/service/src/service.rs)
- [wide integer](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/math/src/uint.rs)

## Exact evidence, no live inference

Independently compiled actual original methods via the previous
checksum-pinned original contextual differential std-only adapter:
`build_block_window`, original bounded heap, exact sampled iterator,
`window_size`, `sample_rate`, `internal_estimate_network_hashes_per_second`,
original Uint192 arithmetic, and exact original RPC size guards and
legacy virtual normalization. Only expose private original methods
through tiny local adapter. Fixture header store and poison DAA/PMT
cache use std-only independent semantic adapters. Original min/max
iterator semantics reproduced with std comparison; no changed original
math or branch logic. No full Rust Cargo node.

- 28 exact original window roster + result comparisons over the original
  header-only first 1,200 Custom450 and first 1,200 GoRef-no-tx archive
  rows. Both archives explicitly skip PoW. Derived every supplied
  GHOSTDAG context independently and checked declared blue score/work
  and DAA. Both prefixes happen to be all-blue; no fabricated real red
  examples. Original Rust and Blood compare all retained ordered ordinal
  rows, counts, and numerical estimates against independently computed
  Python sorted top-k and Python wide arithmetic. Eight actual archival
  estimated values matched, of which GoRef 4 are 496841, 503945,
  500781, 500781 hashes/second (historical modeled source only,
  not estimates of today's network). Custom450's internal numerical
  window permits the same math, but its original RPC pruning depth
  450 prevents an allowed >=1000 request: internal arithmetic not
  represented as success of actual Custom450 RPC.
- 8 synthetic original independent extrema tests (999 rows, equal
  timestamps, 999ms/1000ms/1999ms/2000ms, counterordered extrema,
  near-Uint192 and timestamp bounds);7 source RPC guard comparisons.
- 2 synthetic original varying-window controls: ancient non-DAA
  merge skipped by fixed DAA floor despite request capacity10, and
  actual full 10,000 retained elements with exact 1 hashes/sec.
  Blood also refuses duplicate mergeset, inconsistent DAA, missing
  history, malformed RPC start, and over-resource unsafe requests.
  The 10,000-row check uses synthetic complete contexts, not actual
  current network history or a throughput benchmark.

VM4/4; native6/6; check/lint0. Exact raw original differential digest
`40eb8b48bca2ac8da3af91e0656dfe65d6db481c97228aea895a26b3283c9faa`.
Source only, no stored opaque fixture, binary or copied upstream code
beyond adapters. Native lab loads deterministic temporary binary
regenerated from the existing original public archives; no body replay
or new state store. 

```
RUSTC=/path/to/rustc python3 run_reference.py --keep /tmp/varying-reference
BLOOD=/path/to/blood python3 run_blood.py --engine vm
BLOOD=/path/to/blood python3 run_blood.py --engine native --fixture /tmp/varying-reference/fixture.bin
```

Audit inventory: current fixed DAA target Uint320 math/tie handling,
current sample-index and non-DAA selection, genesis fallback, PMT upper
center eleven/half-up rounding, explicit current profile/activation
parameters, selected-parent cache-hit and cache-miss reconstruction,
large conditional 661/27 rolling numeric caches and historical cover
already have dedicated prior packages. This new variable-window path
closes a distinct RPC-facing numerical gap. An actual live local
consensus service with authenticated ordinary predecessor history,
selected tip/virtual status, complete trusted windows, and adopted
current pruning state is still needed. Generic reuse of intermediate
ancestor sampled cache hits in a complete native store remains a
potential optimization/production integration gap, not a different
difficulty formula or permission to accept incomplete history.

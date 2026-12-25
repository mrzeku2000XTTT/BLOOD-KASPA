# Current sampled past median time window (Blood 0.0.22)

Offline, pure Blood PMT sampling, selected-parent-cache update or cache-miss
ancestor traversal, and exact centered average for pinned Rusty Kaspa
v2.3.0's current mainnet and Testnet-10 10-BPS configuration.

The PMT window is a different window from the difficulty adjustment window:
timestamp deviation tolerance 132 seconds and 10-second sampling interval give
ceil((2×132−1)/10) = **27** samples, sampled every **100** eligible DAA
increments at 10 BPS. Crucially, PMT uses the **DAA blue score eligibility
threshold** from the difficulty manager, based on the full difficulty window
26,440 (661×40), NOT the shorter full PMT window 2,700. The supplied GHOSTDAG
blue score determines this threshold.

## Interfaces

- `kaspa.pmt_window.mainnet_from_cache(snapshot, cache, complete)`
- `kaspa.pmt_window.testnet10_from_cache(snapshot, cache, complete)`
- `kaspa.pmt_window.mainnet_reconstruct(steps)`
- `kaspa.pmt_window.testnet10_reconstruct(steps)`

Each returns `Option<PmtResult>`. A Record contains exactly 32 raw block hash
bytes, unsigned 24-byte big-endian cumulative blue work, blue score, DAA score
and millisecond timestamp. A Snapshot contains the current block summary,
selected parent summary and its entire remaining mergeset of blue and red
members. None denotes unsupported, malformed or incomplete context. The
caller must authenticate these fields and derive the true GHOSTDAG mergesets,
selected parents and, for the cache path, the complete **PMT** cache (not a
difficulty/cache for a different origin). Boolean `complete` does not certify
that data. Linked steps contain current block and ordered selected-parent
snapshots to the required terminating boundary; missing ancestry cannot
stand in for genesis.

- Calculate eligibility and sample index in selected-parent-first order, then
  decreasing blue work and lexical raw hash. Non-DAA blocks are skipped before
  advancing index. Sample when (selected-parent DAA score + eligible index)
  is a multiple of 100. Require supplied current DAA score to agree with that
  accounting at every processed snapshot.
- Retain the largest 27 keys by work/hash in a sorted descending vector
  equivalent to the reference reverse bounded heap. For cache hit inherit
  the existing PMT cache, then add current samples. For cache miss walk
  supplied selected-parent ancestry; stop before an older ancestor whose
  selected parent cannot enter the full window, on correctly identified
  genesis, or at origin only if a full window has already been collected.
  Validate metadata continuity through every visited link, including
  timestamp, DAA score, blue score, blue work and raw hash. Duplicate merged
  identities across processed steps, malformed sizes and history exhaustion
  return None. A supplied extra older suffix can be unused.
- Genesis itself never enters the window. Direct genesis edge is a special
  branch independent of cache completeness, with exact public genesis
  identity/time/DAA/blue-score/work fields required. If zero samples
  survive, return the initial selected parent's timestamp, not an
  ancestor's timestamp.
- Otherwise sort the selected timestamps ascending, frame size
  `min(window_len,11)`, ending index `ceil((window_len+frame_size)/2)`,
  then compute integer `(sum(frame)+floor(frame_size/2))/frame_size`.
  This is the upper of the two possible centered frames for even window
  length and half-up rounding, matching the pinned expression.
- Output includes PMT timestamp, whether it used the selected-parent fallback,
  retained window, exact centered timestamp frame, visited snapshot count,
  processed merge-row count and termination reason. Strict
  `passes_lower_bound(result, declared_timestamp_ms)` tests
  **declared timestamp > PMT**, not ≥.

Explicit scope guards: total mergeset cap 248 including selected parent,
max 8,192 supplied snapshots and max 32,768 processed rows for cache miss;
reject inconsistent work/score ordering and sentinel IDs, and return None
on checked arithmetic overflow (including u64 centered sum and rounding).
Origin sentinel is permitted only for full-window termination. These are
input-contract guards, not a claim of exhaustive Rust error parity.

This does not authenticate summaries, prove GHOSTDAG ordering/membership,
compute actual blue scores/work, reconstruct trusted pruning history, prove
that a claimed cache is correct, handle intermediate cache hits during a
cache-miss walk, implement historical pre-Crescendo activation dispatch or
future timestamp-policy rules, validate proof/body/state, or perform a live
node operation. The current network constants and special genesis branches
are implemented; genesis-walk synthetic cases do not claim historical
pre-activation parity. PMT outputs alone do not establish valid headers.

## Pinned source links

Rusty Kaspa v2.3.0 commit `2607c4629fe3eddad4e957247c6955358fc96e04`,
inspected in supplied checkout:
[SampledPastMedianTimeManager::calc_past_median_time](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/past_median_time.rs),
[window.rs sampling, cache and ancestor traversal](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs),
[difficulty.rs eligibility threshold](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/difficulty.rs),
[constants](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/constants.rs),
[BPS helpers](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/bps.rs),
[genesis](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/genesis.rs),
[header lower-bound check](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/header_processor/post_pow_validation.rs).
No external code or software was fetched in this task.

## Verified

Independent Python oracle uses heapq membership and integer PMT formulas
against synthetic linked summaries and public genesis constants. Every
generated result checks exact retained IDs, centered frame, rounded timestamp,
fallback, visited/processed counts and termination. Tests include 27 true
full-size samples in both execution engines and both ancestor boundaries
(work cutoff and full origin); the two dense cases visit 12 snapshots.
Threshold case distinguishes shared difficulty threshold vs PMT threshold,
and explicit center tests catch lower versus upper centered-frame drift and
half-up rounding.

Blood 0.0.22 (#22a8a91f; store vintage #97d9c993), native Debian clang 19.1.7
x86-64 Linux. Run offline, verdict cache bypassed:
```sh
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
python3 generate.py --check
blood check
blood lint
blood test --engine vm --timeout 180
blood test --engine native --timeout 180
```

Observed:
```
fixture match; dense real-size stop 12
ok: check
ok: 0 lint findings
ok listed=0 picked=41 executed=41 passed=41 failed=0 skipped=0 refused=0
ok listed=0 picked=41 executed=41 passed=41 failed=0 skipped=0 refused=0
```

41 test cases: 8 cache widths from 0 to 27, 2 centered-rounding checks,
2 threshold/sample boundaries, 16 deterministic randomized cached contexts,
2 genesis walks, 2 full-size termination cases, 3 genesis/empty fallback
cases, and 6 negative suites. No historical real PMT windows, independent
compiled Rust comparisons, mining, signing or live operations claimed.

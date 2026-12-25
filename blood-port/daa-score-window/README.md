# Current sampled DAA score and cache update (Blood 0.0.22)

Offline, capability-free port of the **selected-parent cache hit**
path of the pinned Rust v2.3.0 sampled difficulty-window manager. Calculates
DAA score accounting, current mergeset sampled candidates, non-DAA set,
and a bounded inherited difficulty window. This complements the separate
`daa-window` target arithmetic package; no edits to that implementation.

## Public interfaces

`kaspa.daa_candidates.mainnet_from_cache(ghostdag_blue_score, parent_daa_score, parent, mergeset_without_parent, parent_window) -> Option<ScoreWindow>`

`kaspa.daa_candidates.testnet10_from_cache(...same arguments...) -> Option<ScoreWindow>`

All scalar scores use u64. Each Candidate contains exactly 32 raw hash bytes,
24 unsigned big-endian cumulative blue-work bytes, and a blue score. Caller
must supply an authenticated selected parent's metadata and DAA score, the
new block's authentic GHOSTDAG blue score and its complete other mergeset
(blues and reds combined, excluding selected parent), and its selected
parent's **already correctly built** difficulty cache. Empty means the
parent's actual complete window is empty, not cache unavailable.

Returns a ScoreWindow with:
- new DAA score and blue-score eligibility threshold;
- number of DAA-eligible blocks in current mergeset;
- sampled and non-DAA IDs in deterministic iteration order;
- final candidate window in descending (numeric work, raw hash bytes) order.
  Membership matches the reference's bounded reverse heap on valid distinct
  inputs, not its internal heap iteration order.

Current 10-BPS mainnet and Testnet-10 both use a maximum of 661 window
samples, sample every 40 DAA increments, full blue-score window 26,440
(661×40), and mergeset cap 248 including the selected parent (GHOSTDAG K=124).
Wrappers use their exact pinned genesis raw hash and genesis DAA score
(mainnet 1,312,860; TN10 zero).

Rules:
1. `threshold = max(current_ghostdag_blue_score,26440)-26440`.
2. Selected parent is considered **first**, followed by other merged blocks
   descending by work, with lexical raw digest tie-break. Any row with
   blue score below threshold becomes non-DAA and does **not** advance index.
3. For each eligible row, increment index, sample iff
   `(parent_daa_score + index) % 40 == 0`. Result score is parent
   DAA score plus number of eligible rows, independent of number sampled.
4. Retain at most the greatest 661 keys in the union of complete parent
   cache and current eligible samples. A sampled candidate can be outside
   the retained window. Older inherited rows are not filtered a second time
   by current threshold: the reference uses the parent heap directly.
5. Genesis-parent special case marks genesis non-DAA and returns empty window,
   keeping the actual genesis DAA score. These wrappers require consistent
   supplied genesis context, with no other merge/cache rows.

Deliberate package bounds reject duplicate identities, malformed fixed-width
hash/work data, none/origin sentinel IDs, genesis in non-genesis candidate
lists, inconsistent genesis context, scores overflowing u64, and oversized
mergeset/cache arrays. Rejection reflects input-contract protection rather
than blanket network error parity. Sampled and non-DAA records are deterministic
lists; upstream non-DAA is an unordered set. No block identities are generated
or queried by production API.

**Not implemented**: authenticate GHOSTDAG metadata or current/ancestor
membership, infer selected parent, derive blue work or blue score, identify
untrusted or pruned store data, process cache misses by selected chain walk,
reconstruct caches, distinguish a missing cache from an incorrectly supplied
empty cache, implement pre-Crescendo or customized rules, calculate median
time, validate proof of work or transactions, or full consensus. The target
arithmetic package needs authenticated timestamp/compact target rows for each
resulting candidate. Do not treat supplied data as valid just because the
local update succeeds.

## Pinned upstream

Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`, checked in the supplied source:
- [window.rs: sampled_mergeset_iterator, try_init_from_cache, BoundedSizeBlockHeap, block_daa_window](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs)
- [difficulty.rs: lowest_daa_blue_score and internal_calc_daa_score](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/difficulty.rs)
- [GhostdagData ordered mergeset methods](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/model/stores/ghostdag.rs)
- [SortableBlock work/hash ordering](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/ghostdag/ordering.rs)
- [Mainnet and TN10 params](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/params.rs), [constants](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/constants.rs), [BPS helpers](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/bps.rs), [genesis](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/genesis.rs).

## Verification

Independent Python heapq oracle computes row ordering, accounting and top
membership against synthetic public metadata. It compares exact scores,
thresholds, eligible counts and both ID lists, and compares *every* retained
window row's ID, work and score. Tests cover 661-entry cache eviction, 248
total mergeset, current threshold ties, unsigned high work byte, raw-hash
ties, selected-parent-first order, inherited-window preservation, both
genesis cases, u64 score limits, and malformed records. The isolated
selected-parent-first stress test is intentionally synthetic; it checks
the sequence rule, not whether that particular mergeset could have been
produced by GHOSTDAG.

Reproduction and observed results (Blood 0.0.22 #22a8a91f, store vintage
#97d9c993; native clang 19.1.7 on x86-64 Linux):

```sh
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
python3 generate.py --check
blood check
blood lint
blood test --engine vm
blood test --engine native
```

```
fixtures match
ok: check
ok: 0 lint findings
ok listed=0 picked=43 executed=43 passed=43 failed=0 skipped=0 refused=0
ok listed=0 picked=43 executed=43 passed=43 failed=0 skipped=0 refused=0
```

43 named tests: 9 focused score/sampling cases, 24 deterministic pseudo-random
windows, 1 input-order reversal, 1 full-cache eviction, 1 max-size TN10
mergeset, 2 genesis branch cases, and 5 negative suites. No historical genuine
sample window or compiled upstream Rust differential run was obtained; no
live consensus or network operations were performed.

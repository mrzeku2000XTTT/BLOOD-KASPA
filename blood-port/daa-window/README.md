# Current Kaspa sampled DAA target calculation (Blood 0.0.22)

Pure, capability-free arithmetic on a **caller-supplied sampled difficulty
window**. It ports one component of the pinned Rust difficulty manager for
the current mainnet (post-Crescendo) parameterization, not the DAA score,
window selection, block validation, mining, or full consensus engine.

`kaspa.daa_window.mainnet_sampled_bits(rows: Vec<WindowRow>, selected_parent_bits: u32, selected_is_genesis: bool) -> Option<Result>`

- A row contains timestamp in milliseconds, compact target bits, exactly 24
  unsigned big-endian cumulative blue-work bytes, and 32 raw digest bytes
  (not reversed display or numeric little-endian hash order).
- The actual pinned mainnet parameters determine min window size 150 and
  max sampled window size ceil(2641 / 4) = 661. Block rate 10 BPS gives a
  target time of 100 milliseconds and sample rate 40 blocks; hence expected
  duration 4000ms × the internal window length. The public function fixes
  these values. Its private lower-minimum version exists only for focused
  arithmetic tests.
- Below the minimum, return unchanged selected-parent bits (or pinned
  genesis bits 486722099 when caller says the parent is genesis). The
  caller must determine this from the actual consensus state.
- Otherwise select the minimum row by timestamp, then numeric blue work,
  then **lexical raw hash bytes**. Remove exactly that row's target from
  the sum; maximum timestamp includes the removed row. Unique row IDs
  make the ordering independent of enumeration and heap iteration.
- Integer-average the retained targets with division **before** duration
  multiplication; measure max(timestamp) − min(timestamp), at least 1ms.
  Multiply the average by measured duration, divide by expected duration,
  and cap at 2^255−1, then encode the resulting target into canonical compact
  form using the verified v0.6 format helper (source copy; no common
  workspace added). The arithmetic remains exact. Sum is less than
  2^265 and weighted numerator less than 2^319 for any accepted public
  input. Both fit the upstream Uint320 intermediates; checked input bounds
  plus exact BigInt avoid accidental 64/256-bit overflow. No floats.
- Result records compact bits, fallback flag, removed block identity, actual
  and expected durations, and exact unsigned big-endian 32-byte average and
  adjusted (capped) targets; those numerical fields are empty/zero on
  fallback. A mathematically rounded-down zero *output* remains zero, as
  the Rust expression dictates; it is not proof of a valid resulting block.
- Return None for malformed sizes, duplicate identity, malformed/zero or
  out-of-range decoded input targets, exponents above 34, or invalid
  fallback when used. These guards intentionally constrain inputs to a
  validly represented window. The Rust manager trusts upstream stores;
  it may decode malformed inputs differently or panic. In particular it
  returns startup fallback before decoding window targets while this
  independent component explicitly checks rows first.

Do not pass arbitrary unsampled rows and treat the result as consensus
expected difficulty. It does not verify that row IDs and metadata are
authentic, that work is correctly accumulated, that the chosen window is the
correct GHOSTDAG/sampled ancestor set, that selected parent is real, or that
activation/network parameters are correct. Pre-Crescendo history and
custom networks need separate dispatch. Missing historical windows must
remain unavailable rather than fabricated.

## Provenance

Pinned Rust v2.3.0 commit `2607c4629fe3eddad4e957247c6955358fc96e04`:
[SampledDifficultyManager::calculate_difficulty_bits and DifficultyBlock ordering](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/difficulty.rs);
[SortableBlock ordering](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/ghostdag/ordering.rs);
[constants](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/constants.rs);
[BPS helpers](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/bps.rs);
[mainnet params](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/params.rs);
[genesis](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/genesis.rs);
[compact encoding](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/math/src/lib.rs).
All opened from the supplied pinned checkout, not fetched during this task.

## Reproduce

Independent Python generator uses native arbitrary-precision Python integer
arithmetic to independently decode compact inputs, select the minimum by
tuple order, sum remaining targets, integer average, scale and cap then
encode. Fixtures are entirely synthetic bounded records. Actual runtime is
Blood only. Tests inspect intermediate average/adjusted targets and removed
ID in addition to exact output bits, including underflow-to-zero and cap.

```sh
python3 generate.py --check
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
blood check
blood lint
blood test --engine vm
blood test --engine native
```

Native runs need a supported compiler/toolchain. A separately compiled Rust
node or library differential test remains a release gate; passing these
arithmetic tests alone does not demonstrate live consensus compatibility.

## Verified

Blood 0.0.22 (#22a8a91f; store vintage #97d9c993), native clang 19.1.7 on
x86-64 Linux. Executed offline with verdict cache bypassed; no downloads.

```
$ python3 generate.py --check
fixture check passed
$ blood check
ok: check
$ blood lint
ok: 0 lint findings
$ blood test --engine vm
ok listed=0 picked=47 executed=47 passed=47 failed=0 skipped=0 refused=0
$ blood test --engine native
ok listed=0 picked=47 executed=47 passed=47 failed=0 skipped=0 refused=0
```

47 tests: 3 startup/fallback cases, 2 regular public boundary sizes (150 and
661), 1 full-size wide-product cap, 2 timestamp/work/hash tie and order cases,
3 focused numerical cases, 32 deterministic pseudo-random synthetic
arithmetic windows, and 4 negative input suites (bounds, duplicate identity,
record widths and malformed/out-of-range compact values). No actual historical
window, compiled Rust oracle, live node, or network-validation claim.

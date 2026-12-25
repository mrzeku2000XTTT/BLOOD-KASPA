# Composed TN10 DAA declaration check (Blood 0.0.22)

Pure, offline composition of the separate sampled-window candidate and numeric
difficulty packages for pinned Rusty Kaspa v2.3.0's **current Testnet-10** rules.
Given explicit trusted predecessor/mergeset/cache metadata, compare one
header's declared DAA score and compact bits against the locally derived
values. This is the DAA comparison part of pre-PoW header validation, not
complete header or network acceptance.

## Interface

`kaspa.daa_consensus.check_tn10(ghostdag_blue_score, declared_daa_score, declared_bits, parent, mergeset, cached, cache_complete) -> Option<CheckResult>`

Each record includes 32 raw hash bytes, 24 unsigned big-endian cumulative blue
work bytes, blue score, DAA score, timestamp in milliseconds and compact bits.
Caller supplies authenticated current GHOSTDAG blue score, selected parent's
complete record, all other actual mergeset members and actual correctly
built selected parent's sampled cache. The `cache_complete` boolean expresses
caller-supplied completeness; it is not a proof of authentication.

- Reuse the independently previously verified candidate module with exact
  TN10 genesis identity, 10-BPS window/sample parameters and DAA accounting.
- Map the retained candidates back to their supplied header timestamps and
  bits, then invoke the same independently tested integer target routine:
  mainnet and TN10 share these 10-BPS parameters (661 maximum /150 minimum,
  100ms per block, 40 sampled increments, target cap 2^255−1). Its ordinary
  selected-parent fallback is used so **TN10 never gets the mainnet genesis
  bits**. The existing component sources are copied byte-for-byte into the
  standalone package; their original files remain unchanged.
- Compare expected DAA score and bits separately. `Some(CheckResult)` is a
  numerical comparison, containing both booleans, their conjunction
  `passed`, expected values, fallback and genesis flags, current sample and
  non-DAA IDs, retained window IDs and excluded-minimum target ID. Either
  mismatch sets passed=false. The upstream pipeline checks score first
  and exits on mismatch; this offline diagnostic obtains both expected
  numbers when context is valid, without claiming Rust error ordering.
- `None` indicates malformed or unsupported input, including duplicate
  record IDs, invalid input target data, missing complete cache, unsupported
  activation context and degenerate zero adjusted target. Neither None
  nor mismatch can be interpreted as acceptance. Existing component size,
  sentinel and overflow guards remain in force.

## Activation and genesis scope

TN10's Crescendo activation DAA is **88,657,000**. Current sampled arithmetic
has no pre-Crescendo branch in the pinned manager. This composition deliberately
requires selected parent and all supplied non-genesis merge/cache records to
be at or above activation for ordinary validation. It will not extrapolate
a current cache backward, cross the activation boundary, or claim historical
mixed-window correctness. These are stricter scope guards, not a claim that
pinned upstream rejects every historical record. A wrong declared score below
activation still returns a comparison mismatch if the trusted expected
context is current.

Distinct pinned genesis-parent branch: the original manager returns an
empty sample window before consulting cache and marks genesis non-DAA. The
composition accepts only exact known TN10 genesis ID, timestamp, bits,
zero work/blue score/DAA, current blue score 1, and no others or cache rows;
ordinary completeness flag is irrelevant for this direct-genesis branch.
Expected child DAA score is 0 and expected bits **0x1e7fffff**. This isolated
pinned special-case arithmetic is not historical proof of a valid child.

No all-network inference. Full trusted ancestor-cache derivation, genesis
block itself, historical pre-Crescendo rules, mixed activation windows,
GHOSTDAG coloring, ordering and membership, DAA record authentication,
header identity/hash, PoW, timestamps, pruning and block/transaction
validation remain outside the interface. Valid-looking synthetic summaries
do not prove a real DAG state; no caller may mark this result as full
consensus verification.

## Pinned primary references

Rusty Kaspa v2.3.0 commit `2607c4629fe3eddad4e957247c6955358fc96e04`, read in
supplied checkout:
- [HeaderProcessor::check_difficulty_and_daa_score](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/header_processor/pre_pow_validation.rs)
- [SampledWindowManager](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs)
- [SampledDifficultyManager](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/difficulty.rs)
- [TN10 params and ForkActivation](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/params.rs)
- [Constants](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/constants.rs)
- [TN10 genesis fields](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/genesis.rs)

## Verified and reproducible

Independent synthetic fixture oracle uses Python heapq on unsigned cumulative
work plus raw digest order, score/filter/sampling logic, and separate integer
formulas (minimum exclusion, averaging before scaling, max cap and compact
rounding). Tests compare complete window IDs, current samples, non-DAA IDs,
excluded minimum, exact expected score/bits, fallback and claim status.

Executed with Blood 0.0.22 (#22a8a91f, store vintage #97d9c993), native clang
19.1.7 x86-64 Linux. Work was offline; no live headers, transaction generation,
signing, networking or mining. Tests are 4 focused post-activation/sampling
cases, 14 deterministic synthetic contexts, 2 actual-sized 150 and 661
boundary composition cases, 3 independent claim mismatch cases, and 5
genesis/guard suites. The 661 case also exercises the full wide target cap.
No compiled Rust oracle or actual historical full window was used.

```sh
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
python3 generate.py --check
blood check
blood lint
blood test --engine vm
blood test --engine native
```

Observed:
```
fixtures match
ok: check
ok: 0 lint findings
ok listed=0 picked=28 executed=28 passed=28 failed=0 skipped=0 refused=0
ok listed=0 picked=28 executed=28 passed=28 failed=0 skipped=0 refused=0
```

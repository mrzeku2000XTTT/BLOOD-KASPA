# Genesis-to-first-ordinary-spend archive context (Blood)

Pinned Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`, Blood 0.0.22.
This new package extends the exact 40-source-block archive replay all
the way to the first ordinary transaction boundary in the original
custom Devnet Go-reference pruning-depth corpus. The earlier packages
remain unchanged.

**Strict scope:** public original immutable archive, custom Devnet
1 BPS, K20, difficulty window32/sample2/min16, PMT sample10/window27,
finality200, pruning450, skip-PoW=true. This is offline parity, not a
network node, live or default Devnet/TN10/mainnet admission, mining,
nonce search, creation/signing/broadcasting of transactions or funds.

## Distinct replay/context APIs

- `replay(seed, source)`: only exact original chronological prefix
  of rows1–211. Source bodies have **coinbase only**. Return a sealed
  evidence object, original header/sequence/UTXO commitments checked
  through each accepted-past POV, with cloned state getter by row.
  Any unsupported/extra ordinary row, malformed/unknown source,
  incomplete prefix, other bootstrap or unsupported rule fails closed.
- `inspect_first_spend_context(seed, source)`: only **exact rows1–212**.
  Row212 has a real ordinary v0 source transaction. Verify its original
  entire body Merkle commitment and current coinbase, and derive the
  original header's **accepted-past state and sequence** from all
  previous coinbase-only sources. This API returns a separately typed
  `Boundary` containing one **unvalidated ordinary transaction**, NOT
  a qualified block including that spend. `boundary_frame`,
  `boundary_state`, `boundary_rows`, `boundary_coinbase` and
  `boundary_ordinary` expose exact cloned evidence for the separately
  authorized transaction-context adapter. All 205 typed accepted-past
  rows are extracted by the verified selected-chain walk and checked
  against sealed state, including amount, script, script version,
  accepting DAA and coinbase flag. The pending ordinary output must
  remain absent. `prior_frames` exposes the 211 verified coinbase-only
  context rows (does not return the ordinary boundary as an admitted
  ordinary block).

- `inspect_child_context(boundary,source)`: only exact original public
  row214 header/full body. Its complete ancestry is rows0..212; original
  row213 is not an ancestor. Recompute the full supplied GHOSTDAG and
  check row214 selected parent212, ordered blues and eligible [212,211],
  empty reds/nonDAA, blue213, DAA212, exact Uint192 work, actual target
  504923419, sampled PMT1231006606918, actual compressed higher parents,
  original immutable proof digest/level, and source body hash link. Return
  `ChildContext` including original declarations (UTXO/sequence),
  selected-parent's lane tip, exact context digest and inactivity shortcut
  row11/digest. Current coinbase structure parsed; its payout amounts and
  fees, pending ordinary authorization, row214 accepted-state or multi-lane
  sequence are **NOT validated by this helper**. Separate coordinator
  must compare their independently computed roots to these declarations.

## New actual archive proof

212 original header/body pairs (211 coinbase-only source rows, row212
context-only), 189 genuine multi-parent merge rows, **620 accepted
coinbase output occurrences across the different branch POVs**, not unique
current outputs. Verify every original cumulative work, scores, bits,
sequence and UTXO commitment. Use new scalable `ghostdag-bounded-archive`
adapter (512 vertices) for exact ancestry/ordering/colors; all observed
members fit K and are blue, unexpected red rejects. Actual compressed
indirect-parent sets, including incomparable multi-member sets, are
verified using each original immutable proof digest's level. Original
direct first parent is independently checked against the selected parent.

Difficulty/PMT windows now populate and inherit actual selected-parent
cache samples, filter DAA eligibility by blue-score threshold64, exclude
genesis, sample selected parent first then descending work/raw hash, keep
highest sampled work/hash up to32/27 respectively. The observed archive
has no excluded non-genesis member in this prefix. Difficulty fills the
32-sample window first at row66, then evicts low-work observations exactly
and computes actual original targets. There are **179 nonfallback target
calculations**. Source bits feed independent exact own-work and GHOSTDAG
work. PMT reaches 21 samples, using center11 when possible and round-half-up
average. Actual timestamps exceed derived PMT; no full historical
future-wall-clock validation is asserted.

Sequence commitment now crosses the finality-depth200 inactivity shortcut
boundary, not a hypothetical shallow zero forever. At current blue
score at least201, select the latest canonical selected-chain ancestor
with blue score <= current − 201; derive its actual original header
sequence digest. Nine observed non-genesis anchors start at row204;
row212's shortcut solves to row11. The single coinbase lane is touched
on every selected-chain row, so no other active lane or expiry is
asserted here. Actual merge-set miner payload leaves, accepted coinbase
activity and lane-tip updates reproduce every header sequence.

The current coinbase reward vector is validated from eligible source
blue miners' actual payload subsidy/scripts and zero ordinary-source
fees throughout this specific prefix. Only selected parent's actual
coinbase is added to the state: each native UTXO entry uses the *accepting*
POV's DAA. No sibling state leakage or transaction creation. Every
derived original UTXO root must match header. This is not an assertion
of general script validation, arbitrary red/pruned state, non-coinbase
acceptance, multiple active lanes or node qualification.

## Actual anchors

| Original row | Blue/DAA | Verified accepted-past UTXOs | Header UTXO commitment |
|---:|---:|---:|---|
| 40 | 37 / 36 | 33 | `4b0e0c4803d09e81b6b4d8454aa42393de2d05e6c54462f068d9c62660358b98` |
| 128 | 124 / 123 | 121 | `80f9d38bf0e2181527f31303d1465bbe4a8bc021e6ea1df8923e7931e0d36437` |
| 180 | 177 / 176 | 175 | `643c7ba91be1e86b298697a0e5c06cd5ed78ad1ec232b097a19e5ba2f1d3bef4` |
| 211 | 207 / 206 | 203 | `77a22f8a1310c90ef3133deaa228c9a40c5f3d8e32afa0acb6ce2620a39c0f38` |
| 212 (pre-spend only) | 211 / 210 | 205 | `bb50eae8c724445d5dcbab5df505b986d47fbdec9b4339d4e8315dc547e9023a` |

Row212 source header `e34f25e4ee6a8d6568e011b21d1add6c1c90ad708c93ea1fcda8ecf97d7dd7b2`,
selected row209, blues [209,206,207,208,210], exact accepted sequencing
commitment `dce41e94b8d30e6f1df6bceac9c9f0fd08cd35e8602c29a0d727fe2788ac943e`.
Ordinary source transaction ID
`457f02f71dd3e213297f52d816fba5415e0cda2303f5fbb205b3185cf192b69a`;
full hash `f6b75fb89fa615272ab968c6a8ec946698aa0f282a0728c18ffe8851a254b56e`.
Its actual required input is original coinbase outpoint
`e9c6420fe5fbf7b8b8bd2c68090dca866e9d8e17008db0eadb35e11c6433805e:0`,
44e9 sompi, prior accepting DAA6, exact script version0 and bytes.
Source DAA210, selected-parent sampled PMT1231006606918. Difference
between input and declared outputs is one sompi; this arithmetic alone
does not establish transaction validity.

## Cross-check for separately validating original ordinary transaction

The independent source receipt also provides the complete 205 row212
accepted-past records and a logical projection for actual later row214,
not a Blood transaction acceptance result. Row214 selects row212 and
merges row211 (coinbase only). Adding row212's five actual coinbase
outputs at row214's accepting DAA212 gives independently computed base
root `bcb22e56799f17891f956a848cf7f52a464c451e5c0107b587af6caeb2c3ec9f`.
Pure outpoint removal and two actual ordinary source output insertions
at DAA212 yield **exact original row214 header UTXO commitment**
`147704e523eb3aec34d20df7cb608d7a504bfd6b84287014f905732fa9e9caa8`.
Original row214 sequence is
`48819e63d44cb7ad38e367467fd3d30e8d389b1d28919d4eb77a8fc01e9d4c99`,
recorded for the multi-lane verifier, **not claimed derived here**.
Receipt contains all base/remove/add/projected row encodings and roots.
Separate historical transaction-context adapter is required to check
ordinary script, mass/fee/maturity and actual valid acceptance. Neither
the logical projection nor exact root independently establishes those.

## Reproduction and evidence

```sh
python3 generate.py --check
python3 run_tests.py /path/to/blood vm
python3 run_tests.py /path/to/blood native
```

Independent Python standard-library integer/set graph oracle, exact original
header/body preimages BLAKE2b, independent one-chunk BLAKE3 sequence
domains, local libnettle SP800-185 fixed-header proof oracle, independently
memoized integer/ChaCha20 MuHash. Every original header identity and
declared sequence/state root through212 is regenerated; row214 header
context/declared roots are corroborated independently without an admission claim. Source row212
full body is encoded from actual immutable archive data (not a new
transaction). All 212 original supplied-header proof digests/levels
evaluated by the native whole run; original digest failures are
expected under explicit archive skip-PoW, never admitted live. VM tests
sample 20 actual immutable proof digests, 11 original DAA/PMT arithmetic
contexts, 13-row state machine with separate oracle proof fixtures, actual
six-row public replay and refusal cases. Whole monolithic full212 and original row214 header context
explicitly native-only. Runner stages earlier code read-only, hashes
unchanged source bytes, de-duplicates byte-identical dependencies and
moves root-only toolchain pin only in temporary manifests.

**Verified:** 45/45 VM, 46/46 native, zero lint findings, no failed/skipped/refused. Full 212 native state + row214 header context + complete typed boundary extraction passed. Independent source regeneration passed.

No arbitrary ordinary transaction authorization, script or full
multi-lane sequencing, full-sized PMT eviction (not reached here),
red coloring in this corpus, live proof admission, pruning-point
transition, arbitrary sync/state, mining, network or publication.

Pinned primary sources:
[window](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs),
[difficulty](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/difficulty.rs),
[PMT](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/past_median_time.rs),
[inactivity shortcut and virtual process](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/virtual_processor/processor.rs),
[UTXO/coinbase/sequence](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/virtual_processor/utxo_validation.rs),
[public corpus](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04/testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth).

Authority privacy hardening: internal rule/fixture/replay issuers are explicitly private, and test-only oracle proof fixture fields are private where applicable. External direct issuer access is now refused. This is a visibility hardening only; original scoped archive/first-child semantics and immutable fixture evidence are unchanged. Reverified Blood check/lint zero findings, VM 45/45, native 46/46, 2 external compile refusal(s). New source SHA-256 8278557744eeb8afe6558a71e7ced49ee2e68b1c42e49e5499c4f46638c0bfae. Original verification logs remain historical evidence; see the new linear validator privacy-regression receipt for the post-hardening result.

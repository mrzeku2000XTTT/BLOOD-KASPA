# Genesis-rooted archival merge prefix (Blood, offline)

Pinned Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`, Blood 0.0.22.
This package extends the earlier direct-prefix milestone to two **real
multi-parent** blocks, with the complete chronological predecessor data.
It processes only known public fixture rows 1–7 from
`goref_custom_pruning_depth/blocks.json.gz`, under that archive's explicit
custom Devnet **1 BPS, skip-PoW=true** parameters. It is not network
admission, synchronization, mining, transaction construction, signing,
script execution, or a default Devnet/TN10/mainnet consensus proof.

## Verified archived replay

| Source row | Selected parent | Ordered all-blue merge set | DAA | Blue score | DAA sampled rows |
|---:|---:|---|---:|---:|---|
| 1 | 0 (genesis) | 0 | 0 | 1 | none |
| 2 | 0 | 0 | 0 | 1 | none |
| 3 | 0 | 0 | 0 | 1 | none |
| 4 | 0 | 0 | 0 | 1 | none |
| 5 | 1 | 1 | 1 | 2 | none |
| 6 | 3 | 3, 1, 2 | 3 | 4 | 2 |
| 7 | 5 | 5, 2, 4, 3 | 5 | 6 | 4, 5 |

Row6 is the first actual three-parent merge. Row7 has four direct parents.
Both source original sequence commitments are independently regenerated and
verified against header bytes, not copied as expected computation:

- row6 `16815737269ee04a0d3bfea68e99eecc549d72290c8c81c32e4a6c2ad47d3f2c`
- row7 `6b09998e99444de0da31149935454de6a8a7dc87b8a26addb9a7a260bd2b9feb`

Row7's state contains the selected parent row5's sole observed coinbase
output, at accepting POV DAA **5** (not a hypothetical direct child's
DAA2), 44e9 sompi, source script, original transaction ID and index0.
The resulting independently reproduced MuHash root exactly matches row7:
`185725105b2df28fa663d8949bfd021a53c1e883b84f8b7ca975d65850680e71`.

## What is computed

- Sealed configured Devnet bootstrap, original archive hash identities,
  canonical header preimages and actual protobuf body/transaction hashes.
  The entire supplied prefix must be in exact archive order, all direct
  predecessors present. Unknown source, missing/interleaved/extra rows,
  other network bootstrap, and altered header/body fail closed.
- Feed actual header parents and exact compact target work into previously
  validated bounded GHOSTDAG coloring (`K=20`). Compare accumulated
  Uint192 blue work and score to header. The graph is smaller than K, so all
  observed merge members are blue; any unexpected red set rejects. Consensus
  order is selected parent then ascending work/hash. Level0 only for
  GHOSTDAG; compressed higher-level parent arrays are independently checked
  from the complete unpruned graph's measured original-header block levels.
  Higher-level sets of more than one member are intentionally unsupported.
- Evaluate each immutable original supplied-header proof digest to establish
  block level under max-level254. Original measured levels are 2,0,0,0,0,0,6.
  **All seven fail target**, faithfully demonstrating why this cannot
  establish ordinary network admission. No nonce is changed or searched.
- DAA score from selected-parent DAA + eligible merge count. Genesis excluded
  from DAA and reward. Ascend inherited samples, selected parent first,
  then descending work/hash candidates, intervals 2 (difficulty) and 10
  (PMT). Shallow prefix below full score-window threshold64, minimum DAA
  observations16 and no PMT sample, so bits and PMT use exact selected-parent
  fallback. Validate original bits, score, timestamp strictly above PMT,
  genesis pruning point. No claim about historic wall-clock future bound.
- Canonical current v1 coinbase-only body, exact transaction version,
  reserved subnet, no inputs/gas/lock/mass/covenants. Parse actual payload,
  match blue score and custom1BPS first-month subsidy44e9. Validate one
  reward output per eligible blue in ordered merge set, comparing each
  original source payload's reward amount and script. Fees precisely zero:
  no non-coinbase transactions exist. Only selected parent's actual
  coinbase is accepted at global index0, all merged payloads contribute
  their leaf independently. No transaction is constructed or signed.
- Copy selected parent's sealed logical UTXO/MuHash state and add only its
  actual previously unaccepted coinbase output rows, with this POV's DAA.
  Each header UTXO commitment compared to the derived root. Sibling state
  never contaminates selected-parent state. Expose only cloned immutable
  state evidence via `committed_at`.
- Compute exact sequence commitment with selected parent header timestamp,
  current DAA/blue score, selected-parent coinbase activity index0, previous
  lane tip from **selected parent's state**, collapsed sole active lane
  root, shallow-chain genesis-zero inactivity shortcut. Compute all merged
  blocks' miner payload leaves in consensus order, with stripped-length BE
  work encoding and BLAKE3 payload digest, and ordered Merkle root (odd
  missing right = zero). Fold context, activity, state and parent's
  original accepted commitment. Verify current archived root.

## Evidence and reproduction

Independent Python oracle reads the original public archive and uses Python
integer ancestry/work/DAA accounting, standard BLAKE2b, previous independent
public one-chunk BLAKE3, local libnettle SP800-185/cSHAKE oracle for fixed
proof digests, Python integer/ChaCha20 MuHash oracle. Generates actual
original bytes, intermediate hashes and assertions independently of Blood.
No network. Every case and source hash is recorded in
`source-receipt.json`. Public input is bounded to these immutable identities.

```sh
python3 generate.py --check
python3 run_tests.py /path/to/blood vm
python3 run_tests.py /path/to/blood native
```

The runner stages untouched earlier source modules in a temporary declared
workspace, relocates a root-only toolchain pin and deduplicates exact
byte-identical dependency namespaces only in temporary manifests. Compiler
check and adapter lint pass. The full seven-row replay uses more than
64 MiB cumulative VM allocations (the fixed proof matrix repeated across
seven headers). The native test runs the complete production API;
the VM test instead separately computes all seven actual proof digests
and levels, and verifies the complete seven-row state machine with those
independent digest fixtures via a **private** test seam. Public `replay`
always computes the proofs itself, never accepts any supplied digest.
The VM also runs production replay through all six first source rows.
No claim of a monolithic full-seven VM execution. Verified **23/23 VM** and **24/24 native**, with zero failures, skips or refusals in these documented lanes; compiler check and lint (zero findings) passed.

This is an offline source fixture, not a general consensus engine; no
arbitrary DAG topology, red blocks, non-coinbase transactions, script
authorization, long/fully sampled DAA/PMT windows, multi-lane/expiry or
pruned state, full multi-level GHOSTDAG, general live isolation rules,
virtual tip selection across entire archive, actual network operation,
or real ledger mutation.

## Pinned source references

- [GHOSTDAG merge-order](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/model/stores/ghostdag.rs)
- [Parents builder](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/parents_builder.rs)
- [Sampling](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs)
- [Difficulty](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/difficulty.rs)
- [Coinbase reward ordering](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/coinbase.rs)
- [UTXO and sequence computation](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/virtual_processor/utxo_validation.rs)
- [Sequence hashing](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/seq-commit/src/hashing.rs)
- [Archived source corpus](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04/testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth)

Authority privacy hardening: internal rule/fixture/replay issuers are explicitly private, and test-only oracle proof fixture fields are private where applicable. External direct issuer access is now refused. This is a visibility hardening only; original scoped archive/first-child semantics and immutable fixture evidence are unchanged. Reverified Blood check/lint zero findings, VM 23/23, native 24/24, 2 external compile refusal(s). New source SHA-256 8c6d183330f7b2eb2fe283a35d84f73b9fe0bbfcb888ffb6cd57b7d460dd29e2. Original verification logs remain historical evidence; see the new linear validator privacy-regression receipt for the post-hardening result.

# Actual first nonzero storage-mass archive spend: large rooted state

Namespace `kaspa.historical_large`, package
`kaspa_historical_large_state_replay`. Offline fixture-bound Blood 0.0.22
proof of the first nonzero storage-mass original in the complete normalized
Go-origin Custom450 archive. The public source is exactly pinned Rusty Kaspa
v2.3.0 archive `testing/integration/testdata/dags_for_json_tests/
goref_custom_pruning_depth/blocks.json.gz`, SHA256
`b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`.
No private wallet fixture, regenerated signature, network action, or real
fund movement. Previous modules are unchanged.

The full independent whole-corpus audit in
`historical-transaction-replay-later` found no signed multi-input transaction
or repeated consumed outpoint among 5,012 actual original ordinary
transactions across the two spending archives; neither a genuine double
spend nor a contextual source decline was present. This module proves a
different meaningful **actual** boundary previously blocked by the 1,024-row
state limit: nonzero contextual storage mass and exact original signatures.

## Exact proof

- Original source row 641, ordinal 1, is the first ordinary source with
  declared storage mass 2. All earlier ordinary source commitments were 0.
  Source state 1,063 authentic UTXOs; root
  `3b572b04ed68409f771bd3fb2def16591ddee611f16133bc7f9a90e7fa5cac60`.
  Complete canonical UTXO preimages authenticate against original header.
  Input amount 10488 sompi, accepting DAA 638, existing noncoinbase output;
  the actual public original Schnorr signature is verified, not remade.
- Source row 641 first enters the accepted past at original child 645;
  selected 644, ordered sources [644,641,643,642]. Selected prestate 1,067
  rows, root
  `126493d4ee849a5d4f4f0a3b6d1c26872104e564fb87ad4b9d60c0c38f678535`.
- Four original ordinary source transactions each commit mass 2. The
  native Blood adapter verifies all four original signatures against complete
  authenticated predecessor state; per-source IDs, full hashes, fees, spent
  outpoints, accepting DAA and signature digests match independent oracle.
  Actual total fee 6 sompi, storage 8, compute 8144, transient 5056. There
  are no declined candidates in the actual source roster.
- Actual child row 645 has 1,073 resulting rows and its original header
  commitment
  `ede2b44a1fae5406507d664fe190b4ad0dbdb71017b6df3726de5952aaf8d910`.
  A second full Blood root rebuild from the output rows matches. Child's own
  original ordinary signature is also validated at its own DAA, not applied.
- Independent Python selected-parent/materialized state/MuHash and genuine
  public signature replay reached all 646 header rows 0–645. State preimages,
  source and child receipts are in exact original-path `source-receipt.json`.

The fixture uses current pinned Rust-normalized Go-reference Devnet test
parameters, not live historical Mainnet or TN10 assumptions: 1 BPS, K20,
coinbase maturity 200, Crescendo activation 0, storage mass parameter 10000,
mass factors 1/10/1000, PoW skipped by test fixture. Same exact body/header
hash validation as the prior fixture-bound adapter, checked ordered source
batch and root; no unverified generic admission.

## Differences from the earlier materialized-state implementation

`Bound` now stores only the complete unique validated row vector plus opaque
incremental MuHash. It does not pass a made-up partial witness through the
older bounded state API. `bind_source` checks every row, duplicate outpoints,
canonical UTXO element and full original root, up to a hard 8,192-row and
8 MiB complete encoded-state bound. Verified diff removals must exactly match
existing row preimages; duplicate removals and additions or unremoved
output collisions fail closed. Every signature input lookup occurs directly
against the entire sealed row set, and source batches use one immutable view.
Accumulate only exact validated diffs. Complexity is deliberately linear
lookup/duplicated row scan; a scalable persistent indexed implementation
and benchmarks for an 8,192-row ceiling are not yet claimed. Actual tested
native states are 1,063/1,067/1,073 rows. The full-corpus independent Python
audit reached max 6,820 rows, but those are **not** claimed native replay.

Public API remains `bind_source`, `accept_child`, `verify_own_input`,
`verify_own_all`, `child_bound`, `rows/root/daa/at/block_id`,
`source_receipt/source_count/accepted_count/declined_count/fees/masses`,
`own_spends`, `coinbase_diff`; use `count(Bound)` rather than old
`State` accessor. It supports exact known row identities 641–645 and only
actual 644→645 roster. Other archived rows are intentionally unsupported;
source receipt authority is static and bound to exact original headers.
No new arbitrary network acceptance or general script coverage. The actual
stored transactions are single-input v0 native standard P2PK, SIGHASH_ALL;
the package's bounded multi-input code is not claimed proven by these
single-input originals.

## Reproduce

Verified Blood compiler 0.0.22, local clang-19, workspace-backed TMPDIR.
`./test.sh --native` stages exactly the source-only package and dependencies,
materializes public source checkpoints if absent, regenerates independent
expectations with `--check`, then check/lint, VM, native. Final
`verification.log`: zero lint findings, VM 4/4, native 6/6. VM covers
non-rooted original signature plus exact mass2 and wrong-mass mutation,
duplicate-row/removal and incomplete-state binding refusal, and fixture parser
guardrails. Native additionally checks complete 1,063-row source proof and
actual 1,073-row child transition/root rebuild. No full rooted VM pass is
claimed. The initial fixture used a fixed array where Vec<u8> was required;
the initial refusal is kept in `initial-test-type.log` and not counted.

The original source receipt is 1,069,542 bytes SHA256
`83b3b3fcdc77a29ed54e0c06478589687053661435c6a4cad40d099230334add`.
The native fixture test source is 428,743 bytes SHA256
`6ce0ffa51d21837a0896b85126e14be4272271f6197d787628e8476670f1cd89`.
For source-only publication, use the compact ASCII gzip/base64
`checkpoints/` manifest and its two data chunks plus `materialize.py`, and
omit the two duplicate generated originals. `python3 materialize.py`
restores the exact original paths on fresh checkout only when absent,
preserves matching data, and rejects mismatches/symlinks. See
`checkpoint-verification.log` showing exact absent-only replay and refusal
checks. All source inputs public; no published executable or wallet material.

Upstream source:
<https://github.com/kaspanet/rusty-kaspa/tree/v2.3.0/testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth>,
<https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/mass/mod.rs>,
<https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs>,
<https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/src/pipeline/virtual_processor/utxo_validation.rs>.

# Genesis-rooted forty-block archive replay (Blood, offline)

Pinned Rusty Kaspa 2.3.0, commit `2607c4629fe3eddad4e957247c6955358fc96e04`;
Blood 0.0.22. Extends the earlier seven-block merge prefix in a **new
package**. The only public inputs accepted are exact chronological
prefixes (rows 1 through 40) of the original public
`goref_custom_pruning_depth/blocks.json.gz` custom Devnet archive. The
archive explicitly overrides blockrate to **1 BPS, K=20, skip PoW=true**.
This is not default Devnet/TN10/mainnet acceptance, a functioning node,
mining/nonce searching, transaction signing, funds movement, or networking.

## Concrete new coverage

- Forty original immutable header/body pairs, **35 genuine multi-parent
  merges**, all their ancestors included. Actual independent GHOSTDAG
  blue score and full accumulated Uint192 work, actual direct and
  compressed indirect parent sets, ordering, complete source hash links.
  Row24 adds two incomparable higher-level parents (rows23 and22);
  this is no longer the previous singleton-only indirect-parent check.
- Forty accepted selected-parent coinbases at their correct archived POV,
  **96 accepted output occurrences across the forty branch states** (not
  96 unique or current UTXOs). Every actual emitted block reward output
  is validated against its eligible source miners' payload and amount.
  The final row40 accepted state has **33 exact logical UTXO rows**, and
  the native full test separately inspects each outpoint, amount, script,
  version, coinbase flag and accepting DAA. Sibling states stay distinct.
- Original source header work, accepted sequencing commitment and UTXO
  commitment reproduced for all forty rows, not just the last row.
- The first real difficulty change occurs at original row34: 16 samples,
  removed minimum-time row2, 30,376ms measured versus 30,000ms expected,
  compact target **505555033**, up from 505527324. Rows34–40 perform
  seven non-fallback target computations. Their later changed bits feed
  per-block work into subsequent GHOSTDAG calculations. PMT samples
  (interval10) first occur at row13; later multiple samples use the
  exact sorted central average (up to 11, ties rounded upward).
- All forty original header proof digests and levels calculated on
  the original immutable public inputs. All fail their advertised
  target, as expected in this explicit skip-PoW archive. No original
  nonce is modified, generated, or searched.

## Actual reference anchors

| Row | Selected parent | Blue score | DAA | UTXO count | Header UTXO commitment |
|---:|---:|---:|---:|---:|---|
| 7 | 5 | 6 | 5 | 1 | `185725105b2df28fa663d8949bfd021a53c1e883b84f8b7ca975d65850680e71` |
| 10 | 7 | 8 | 7 | 5 | `3d5f46abecd6962b6c5095c93e9d6664a73cf10a70d78fd47cc91121400e03cd` |
| 13 | 11 | 13 | 12 | 9 | `58dded10e07084082f7ae16bd339cf26b80d5d74ffa6c07a6aa4653e0ea0b81f` |
| 24 | 23 | 24 | 23 | 20 | `d1bb4ddf931095bca835cdc99fe97f651690e7aa1f01ca9d4f3a88ffeeea71a7` |
| 34 | 30 | 33 | 32 | 28 | `95bc767e8b739bf55eeb15e17ff4b48b46a03e0978cae656a8abdd4ff16a440a` |
| 40 | 35 | 37 | 36 | 33 | `4b0e0c4803d09e81b6b4d8454aa42393de2d05e6c54462f068d9c62660358b98` |

Row40 exact accepted sequencing commitment:
`cc879413a358a186390f67ccbcd7e4a33b979ed3d1290f06dbbae259662e5840`.
The complete per-row source and intermediate values are in
`source-receipt.json`, independently generated from public archive
data, not collected from the Blood implementation.

## Algorithm and constraints

The code retains the earlier public fixture identity guard and sealed
bootstrap/state witness. It parses canonical original header/body bytes
and validates hash links, exactly one current v1 coinbase and the reserved
subnet, no inputs/mass/lock/gas/covenants. All source transactions in this
bounded prefix are coinbases. GHOSTDAG uses the shared previously tested
finite ancestor algorithm and real per-block compact work. Its returned
level0 blue set must contain the selected parent first and no red block.
The independent oracle confirms every strict-past peer's anticone remains
within K. Parent-level checking uses measured immutable proof levels and
the ancestor antichain, verifying equal cardinality and set equality (the
same as pinned Rust's fallback when level-array order differs).
Block timestamps must exceed derived PMT and pruning point stays genesis;
this does not implement every header isolation or historical future bound.

DAA eligibility threshold64 and shallow blue scores mean all non-genesis
members are eligible. Candidate sampling follows selected parent first,
remaining merge descending work/hash; cached selected-parent samples
are inherited. Difficulty window actual bound32, min16, sample rate2,
target interval1000ms. Remove timestamp/work/hash minimum; exact widened
integer target average, duration ratio and maximum target cap 2^255−1,
compact encoding. Check each expected bits against header. Below min16
inherit selected-parent bits. PMT sample interval10, max27; average up to
11 centered timestamps, with exact round-half-up. The archive prefix does
not overfill either window; full-window eviction is not asserted here.

Accept precisely the selected parent's actual coinbase, with each output
at this accepting POV DAA. No sibling coinbase is inserted simply because
it earns a mergeset reward. Validate the current coinbase payout vector
from eligible blue blocks' nominal source payload subsidies, zero fees,
and exact payout scripts. The custom 1 BPS deflation month0 subsidy is
44e9 sompi; genesis is excluded. Apply the actual accepted outputs to
the selected parent's sealed UTXO view/MuHash state, compare exact
header root. Sequence commitments use the actual selected parent's lane
tip, one accepted coinbase activity at global merge index0, each merged
block's miner payload leaf in consensus order, collapsed singleton active
lane and shallow genesis inactivity shortcut. Recompute all intermediate
hashes and compare header sequence. No borrowed state from another branch.

### Ordinary transaction boundary — not misrepresented

A complete corpus scan found the first actual ordinary (non-coinbase)
transaction in the 265-block `goref-1060` archive at row207 (DAA205,
three total transactions), and in this custom pruning archive at row212
(DAA210, two total transactions). The 5,000 no-tx archive contains none.
These exceed the prior bounded GHOSTDAG graph limit128, and the current
replay's explicit maximum40, and require larger window/eligibility,
pruning and sequence-lane history plus complete script/UTXO authorization.
**This package does not accept or validate any non-coinbase spend.**
No claim about those source bodies' script validity or actual acceptance
is made. The new accepted-transaction evidence is specifically coinbase
replay with real multi-output state, not generic transaction consensus.
The boundary hash/counts are recorded in the source receipt.

## Reproduction

```sh
python3 generate.py --check
python3 run_tests.py /path/to/blood vm
python3 run_tests.py /path/to/blood native
```

The independent Python oracle uses the pinned original corpus, native
Python arbitrary precision, complete ancestry/K checks, standard BLAKE2b,
independent vetted one-chunk BLAKE3 fixture, local libnettle cSHAKE fixed
header proof oracle, and integer/ChaCha20 MuHash oracle. Only the previous
generator setup/function definitions are loaded; no prior source or
fixture is changed. The runner stages unchanged sibling source files
with hashes and temporarily deduplicates two byte-identical code
namespaces/relocates the root toolchain pin. Native runs all 40 real
blocks via the production public proof-computing path; VM runs separate
fixed-header proof tests and sample-arithmetic fixtures, plus smaller
actual prior-prefix test and whole-context state-machine test with
independently checked supplied proof values via private test-only seam.
Public API never accepts caller-provided proof witnesses.

**Verified:** 65/65 VM, 66/66 native, zero failed/skipped/refused. Compiler check
and zero lint findings. Native runs the complete forty-row public API; VM
computes all forty proofs separately, thirteen-row state replay with
independent proof witnesses, six-row public production replay, eleven actual
DAA/PMT arithmetic cases, and fail-closed tests.

This bounded milestone does not validate arbitrary headers, arbitrary
branches, red coloring in live operation, all higher-level GHOSTDAG data,
transactions besides coinbases, scripts, full-sized sampled cache windows,
expired/inactive sequence lanes, deep pruning, ordinary proof-of-work
admission, persistent node state, IBD, or any network/funds operation.

## Pinned primary source

- [GHOSTDAG merge order](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/model/stores/ghostdag.rs)
- [Compressed parent validation](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/header_processor/post_pow_validation.rs)
- [Difficulty](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/difficulty.rs)
- [PMT](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/past_median_time.rs)
- [Window sampling](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs)
- [Accepted-state and sequence commitment](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/virtual_processor/utxo_validation.rs)
- [Original public corpus](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04/testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth)

Authority privacy hardening: internal rule/fixture/replay issuers are explicitly private, and test-only oracle proof fixture fields are private where applicable. External direct issuer access is now refused. This is a visibility hardening only; original scoped archive/first-child semantics and immutable fixture evidence are unchanged. Reverified Blood check/lint zero findings, VM 65/65, native 66/66, 2 external compile refusal(s). New source SHA-256 e227abb1f06bdbaf6ca91bde5ec596ee4ed4d3d937b55351e840db4703e98b4e. Original verification logs remain historical evidence; see the new linear validator privacy-regression receipt for the post-hardening result.

# Coinbase context validation (current canonical v1)

Offline Blood validation of **actual supplied canonical full transaction hash
preimage bytes**, not wire transactions. Pinned Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`. This package does not create an
expected transaction, output wire transaction bytes, operate a ledger, mine,
sign, connect to a node, or transfer funds.

## Scope and binding

The pinned virtual processor compares the full hash of the provided coinbase
to an expected coinbase transaction assembled from known GHOSTDAG/reward data
and the miner information in the provided payload. The pinned body context
separately checks blue score and subsidy. This implementation instead checks
all byte-determining fields directly on a strict, read-only parsed canonical
preimage, binds the actual BLAKE2b-256 digest (public fixed TransactionHash
domain) to the expected caller-supplied full hash, and reuses the checked
`coinbase-reward` accounting module. As a result, it does not need to construct
an expected transaction merely to compare its hash.

- `validate(network, data, ctx, blues, reds)` requires affirmative complete
  trusted context; header and GHOSTDAG expected blue scores must agree. It
  hashes the same parsed bytes, checks actual payload blue score and the exact
  subsidy schedule for the supplied DAA score, and then validates payout
  order, count, amount, script version and script bytes against independently
  supplied complete reward witnesses (blue destination scripts are attached to
  their source block identity). It checks the red total only **last**, with
  destination script/version taken directly from the parsed payload, never
  from an unrelated caller-supplied current-block script. Non-DAA blue
  subsidy/fees are skipped; non-DAA red fees survive; zero blue/red rewards
  are omitted, as in the pinned source.
- The v1 hash-preimage parser reads all field widths in order, requires the
  current pinned version 1, zero inputs, exact reserved coinbase subnetwork
  (`01` + nineteen zero bytes), zero lock time, gas and storage-mass commitment;
  outputs must have absent covenant flag. It reads all bytes, rejects
  truncation/trailing data and does not accept a partially parsed object.
- It enforces the pinned coinbase isolation output limit **GHOSTDAG K + 2 =
  126**, not the 248 mergeset-size limit; output scripts at most 150 bytes,
  individual output values strictly positive and no greater than MAX_SOMPI,
  checked total also no greater than MAX_SOMPI. Payload limit and breakdown use
  the preceding verified coinbase codec. Some checks deliberately short circuit
  earlier than the Rust multi-stage isolation/virtual processor pipeline.
  Rejection categories are local precise diagnostics, not a claim of identical
  error priority across the full Rust pipeline.
- No historic v0 or genesis validation is inferred. The source expects the
  current Toccata version for this expected-reward comparison; this package is
  not a general historical coinbase parser. Subsidy boundaries can still be
  tested numerically at historical DAA scores in synthetic v1 inputs. Current
  pinned default network parameters are used; custom overrides are out of
  scope. Accepted shape is much smaller than the explicit 65,536-byte raw
  preimage upper bound. All supplied script bytes are opaque data.
- Accepted receipt records the actual full hash, blue score, scheduled subsidy,
  output count, and combined red reward. It is **not** an admission receipt,
  proof of payment, Merkle proof, or independent confirmation of authenticated
  state. A caller must establish the actual body/leaf/expected hash,
  authentication of header, GHOSTDAG, source reward amounts/fees and script
  witnesses, selected-parent and non-DAA membership, completeness, genesis or
  historical paths, UTXO/state, isolation and other context checks. The wrapper
  deliberately cannot infer these from a proposed coinbase alone.

Standalone package includes four byte-identical source dependencies from
`coinbase-reward` (`coinbase.blood`, `subsidies.blood`, `params.blood`,
`genesis.blood`). No earlier modules changed.

## Independent evidence

`generate.py` extracts current version, amount, size and output-count limits,
hash domain, published subsidy table and historical gates directly from the
pinned Rust reference. Standard Python struct packing builds **test-only
canonical hash-preimage fixtures**, not transaction wire bytes, and computes
BLAKE2b independently. Python independently produces expected blue/red reward
amounts from synthetic witnessed rows. Accepted and changed-invalid preimages
are all separately hashed so a stale claimed hash cannot mask wrong payout
amount/scripts. Explicit mismatch tests additionally cover the supplied
digest itself.

**88 tests**: 38 accepted synthetic contexts (including one source-public
mainnet payload embedded in an explicitly synthetic version1 context), 43
negative synthetic contexts, 6 actual archived public-source bodies, and
one test rejecting all 177 strict prefixes of a mixed valid raw preimage.
Synthetic controls include mainnet/TN10 historical/current subsidy equality,
complete/duplicate/malformed witness checks, omitted red fees, reward amount
and script/version changes, wrong output order, boundary MAX_SOMPI and total,
K+2=126 output acceptance vs 127 rejection, 150-byte script/204-byte payload
limits, missing mass/covenant/version/gas/subnetwork/trailing bytes.

For the actual archived bodies, use two single-transaction non-genesis blocks
from each of the three bundled `goref` corpora (first row and first row with
nonempty outputs). Independent full preimage hashes exactly equal each
source header's single-transaction Merkle root. The Blood parser reads the
actual payout/output values and script bytes, and digest matches source.
**These are custom 1-BPS test corpora** (1,000 ms rate, deflation DAA0,
Crescendo activation0), not default mainnet. Under the default mainnet
schedule the archived payload subsidy must be rejected; these archive controls
assert WrongSubsidy, not a false claim of default-net reward acceptance.
Public payload embedded in synthetic context is also not a historical block
replay. No actual rewards or real-world transaction operations are attempted.

`source-receipt.json` records SHA-256 of 10 bundled upstream sources, 3
archived source files with exact public fixture hashes and row indices,
and 4 verified identical dependencies. Oracle is source extraction, Python
canonical hash bytes/struct/hash/arithmetic, not execution of upstream Rust.

Run with verified Blood 0.0.22 and native clang-19 toolchain configured offline:

```sh
python3 generate.py --check
blood check
blood lint
blood test --engine vm --timeout 180
blood test --engine native --timeout 180
```

Verified: source and fixture regeneration match exactly; check passed, zero
lint findings, **88/88 VM and 88/88 native**, zero failed/skipped/refused.
The fixture receipt contains the full archived provenance.

## Pinned references

- [CoinbaseManager](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/coinbase.rs)
- [Virtual processor coinbase expected hash comparison](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/virtual_processor/utxo_validation.rs)
- [Body blue score/subsidy context](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/body_processor/body_validation_in_context.rs)
- [Coinbase isolation and output ranges](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/transaction_validator/tx_validation_in_isolation.rs)
- [Full transaction hash preimage layout](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/hashing/tx.rs)
- [Consensus parameter tables](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/params.rs)

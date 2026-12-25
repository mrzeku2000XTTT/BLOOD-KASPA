# Bounded genesis-to-first-child checks (offline)

Native Blood implementation of the pinned Rusty Kaspa v2.3.0
genesis-to-first-child boundary, commit
`2607c4629fe3eddad4e957247c6955358fc96e04`. Composes the sealed
`genesis-bootstrap`, pinned network parameters, existing canonical
header/body parsers, coinbase codec/context/reward arithmetic, sequence
commitment primitives and empty logical/MuHash state.

No mining, nonce search, PoW verification, live networking, wallet operation,
transaction construction, fund transfer or block admission is performed.
Synthetic input fixtures use fixed nonce and invented public test bytes.
They prove the checks exercised, not valid blocks on a live network.

## Exact bounded class

A current version2 header with exactly one direct parent, the configured
genesis, and a single represented parent level; one version1 coinbase
transaction, no inputs, no outputs, zero gas/locktime/storage mass, and exact
reserved coinbase subnet. The verified genesis must have an authenticated
empty UTXO commitment. Mainnet explicitly fails closed with
`NeedsCheckpointImport`; its historic checkpoint state is not acquired or
replaced with empty state. No higher-level parent derivation, alternate
genesis, sibling/mergeset branches, arbitrary configuration overrides,
arbitrary historical version or noncoinbase transactions are handled.

`verify_default(seed, header_preimage, body_fixture, expected_hash)`
accepts the previous sealed genesis and actual supplied raw canonical
header/protobuf body bytes. Recomputes the actual header hash against the
explicit expected identity, parses the real transaction and verifies its
Merkle root. Current header's parent, blue score/work, bits, DAA score,
strictly-later-than-genesis PMT, pruning point, and sequence/UTXO roots must
equal the derived genesis-boundary values. This is a **bounded structural and
contextual subset**, not all header isolation rules. No historical
wall-clock observation is supplied, so no future-time upper bound is claimed.
The lower PMT bound is enforced.

The first child has genesis as sole blue, selected parent, and non-DAA
member. Its blue score is 1, blue work is the previous precise
`calc_work(genesis.bits)`, DAA score and bits stay at the configured genesis
values because genesis's fixed timestamp is excluded from sampling, PMT
fallback is genesis.timestamp, and first-child pruning/shortcut anchor is
genesis. Its expected coinbase has no outputs because genesis is an
excluded blue with no accepted fees. The payload must carry actual blue score
1 and the correct configured subsidy. The default profile uses the previous
full canonical coinbase context/ordered reward validation.

The actual parent genesis coinbase is accepted at index zero, but has no
UTXOs. The checked empty MuHash and logical state transition is genuinely
applied through the preceding immutable state module, not merely an expected
root copied from the child header. The child header's accepted root equals
the genesis bootstrap's verified virtual sequence seed.

## Public archives have explicit custom parameters

`verify_archive(seed, profile, header_preimage, body_fixture)` supports the
**three actual source row-1 identities only** (not arbitrary overrides):
`Goref1060`, `Goref5000`, `GorefCustomPruning`. The exact known archive
header identity must match its designated pinned fixture before the same
header/body/state checks run. Seed must be configured **Devnet** genesis
and cannot be TN10 or mainnet.

All three archives use custom target time 1,000 ms (**1 BPS**), historical
target100 ms, always-active Crescendo, deflation DAA0, explicit skip-PoW=true,
storage parameter10,000 and DAA sample interval2/PMT10. Their complete
original override JSON is preserved in the source receipt. The code returns
a relevant rule snapshot including both different pruning/mergeset/depth/
timestamp/sample-window configurations, rather than pretending that these
are default networks. Only the checks in the bounded class are performed.

Their verified first-child DAA0 requires the published exact month-zero
**44,000,000,000 sompi** subsidy at 1 BPS, not the default Devnet
4,400,000,000 or default TN10 schedule. Custom child payload is parsed and
checked with these exact known archival conditions; the fixed shape and
previous accounting descriptors verify there are no rewards (excluded
genesis). It is not passed off as a default-profile context validation.
All three actual archive first-child bodies reject under default Devnet
subsidy, default TN10 context, and wrong archive identity. The receipt
always records `pow_checked=false`, even when source config skipped PoW.

## Next virtual state (sole first-child parent)

Virtual selected parent and sole blue becomes the actual child, eligible
(non-DAA set empty), blue score 2, cumulative 192-bit blue work is a checked
sum of two identical block-work values, DAA advances from zero to one.
The bounded sampled windows have no samples at that score for these profiles
(and a <=1 sample window would be below minimum DAA size); exact fallback
bits and PMT are child.bits and child.timestamp. No UTXO changes: the empty
child coinbase is accepted at index zero. Virtual reward metadata is the
actual child's subsidy/script with zero fees; no payout transaction is made.

The previous genesis sequence calculation now corresponds to the actual
first-child's header sequence root and one persisted active lane.
For the virtual next sequence calculation, keep the same coinbase lane
key, use its **previous lane tip** from the verified genesis sequence seed
(not a fresh parent-commit anchor), hash the child's actual v1 transaction ID
as the single activity leaf, and update the collapsed singleton SMT root at
virtual blue score 2. Context is child's timestamp, DAA1 and blue2. Miner
payload leaf uses actual child header blue work's stripped big-endian
variable length. The shallow chain's inactivity shortcut folds genesis's
zero accepted-root field. Final virtual sequence hash uses the **actual
child header's parent-sequence root**. No general SMT update/store,
pruning or sync is inferred.

The returned witness fields are private; evidence and checked empty state
are provided as independent copies. It is a local derived witness for
the specified checks, not authenticated admission or a persisted ledger.
The caller still needs trust in chain/DAG context, actual PoW and all
admission/persistence/sync layers beyond this explicit class. There is no
current-network proof or live testnet assertion.

## Independent evidence

`generate.py` reads original public Go-reference gzip/JSON, their
genesis/first child header and transaction bytes, and their unmodified
override config. It independently packs the header/hash-preimage fixture
and body protobuf fixture; computes actual header, full transaction
hash and BLAKE3 v1 ID with Python standard-library BLAKE2b and earlier
independent public-domain one-chunk BLAKE3 oracle; derives virtual score/work,
DAA/window/rewards and all twelve next sequence intermediate/final hashes.

All three actual source first-child identities, original Merkle roots and
declared sequence commitments match. Independently computed **next virtual
sequence roots also match actual direct-successor header fields** in the
Goref5000 row2 and GorefCustomPruning row5 archives: respectively
`22535001de68a73fdc4e0a41fdafe682941f152663d5a4f1d4019ce086d80956` and
`99b1320e465ed58d73f970e9d15cb31af6a83eba8dd394bb81f575c5752ebec8`.
These corroborate the specialized singleton-lane progression, not all
consensus rules of those child blocks.

46 tests: 3 actual archive first children and 2 direct-successor sequence
corroborations; matching-hash and mismatched-profile archival controls;
explicit synthetic configured TN10/Devnet/Simnet structural fixtures (no
PoW); immutable evidence and mainnet checkpoint guard. Rehashed synthetic
wrong-field controls cover every derived header field, parent levels,
coinbase shape/payload/subsidy, mismatched body root/digest and bad transaction
count. Every positive fixture remains empty state. No fabricated default
network acceptance claim.

`source-receipt.json` holds complete original archive override configs,
public fixture identities and hashes, exact independently expected fields,
actual successor corroboration records, and SHA-256 of upstream source
and prior oracle/seed receipts. The harness stages earlier source files
byte-identically, relocates the sequence-commit root-only toolchain field,
and temporarily shares the byte-identical coinbase-reward source via
coinbase-context-validation rather than duplicating namespaces. No prior
package source or manifest is changed.

Run with the verified offline Blood 0.0.22 compiler and native clang-19
configured, using a workspace TMPDIR:

```sh
python3 generate.py --check
python3 run_tests.py /path/to/blood vm
python3 run_tests.py /path/to/blood native
```

Verification: fixture/source receipt regeneration exact, compiler check passed,
adapter lint zero findings, **46/46 VM and 46/46 native**, zero failed,
skipped or refused. No upstream Rust executable or node/network was used.

## Pinned references

- [Genesis and configured params](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/params.rs)
- [Genesis DAA window special case](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs)
- [Difficulty fallback](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/difficulty.rs)
- [GHOSTDAG score/work](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/ghostdag/protocol.rs)
- [Pruning point/sample initialization](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/pruning.rs)
- [Virtual UTXO acceptance and seq_commit update](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/virtual_processor/utxo_validation.rs)
- [Virtual state and inactivity shortcut](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/virtual_processor/processor.rs)
- [Coinbase reward rules](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/coinbase.rs)

Authority privacy hardening: internal rule/fixture/replay issuers are explicitly private, and test-only oracle proof fixture fields are private where applicable. External direct issuer access is now refused. This is a visibility hardening only; original scoped archive/first-child semantics and immutable fixture evidence are unchanged. Reverified Blood check/lint zero findings, VM 46/46, native 46/46, 1 external compile refusal(s). New source SHA-256 99131b50523314f432238097a59ced3d4b4ec274b0004a6369992a8ba9c4d182. Original verification logs remain historical evidence; see the new linear validator privacy-regression receipt for the post-hardening result.

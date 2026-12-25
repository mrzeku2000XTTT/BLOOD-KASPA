# Later archival ordinary transaction replay, per-source acceptance and state

Independent extension of historical-transaction-acceptance, scoped to the
exact original public Go-origin archives normalized by Rusty Kaspa v2.3.0
into its current custom Devnet test format. Pinned Blood 0.0.22. No previous
source changed. No keys, signing, network, funds, new transaction generation,
chain admission or persistence. The historical custom profile is unchanged:
Crescendo active at DAA0, coinbase maturity 200, storage parameter10000,
byte/script/sigop mass prices 1/10/1000; later coinbase v1, ordinary v0.
Not a pre-Crescendo historical-network proof, not ordinary TN10.

## Reusable bounded verified adapter

`bind_source(corpus,ArchiveBlock,complete_rows)` validates exact recognized
archive row/header hash, canonical original body Merkle commitment and
body isolation, derives actual UTXO root and binds immutable materialized
state to the original header root. Corpus row identity and source roster
are generated from actual complete public original prefix; not caller
supplied trust flags or fabricated anchors. Unknown/missing row/root
refuses. Earlier historical package independently reconstructs the
first ordinary coinbase-only selected paths directly from genesis; this
extension's independent generator reconstructs every earlier full state
and exact header root through each boundary and supplies real rooted
starter row sets. The Custom source rosters/header/root/DAA are also
cross-checked against the independent `archive-context-windows` genuine
native header-context proof's source receipt.

`accept_child(selected:Bound,merged:[ArchiveBlock],child:ArchiveBlock)`
has no hand-written case for particular child source ordinals: selects
the applicable exact source roster from the generated full-prefix map;
requires every actual source/target identity/complete body and ordered
roster. Verifies selected parent's own standard scripts at source DAA,
accepts exactly its actual coinbase at accepting child POV, then runs
all ordinary transaction candidates in each source against an **identical
immutable composed view before that source's batch** (as in pinned
`validate_transactions_with_muhash_in_parallel` and existing body
isolation independence checks). Only after all candidates in that
source are determined does it apply its combined accepted diff. A selected
parent definite failure aborts. A supported deterministic non-selected
failure is recorded as a declined original transaction by ordinal,
identity, full hash, reason. Unsupported script shape, nonzero locktime
(no authenticated PMT passed to this engine yet), unknown context range,
arithmetic error, local resource/bounds failures and output collisions
are never mislabeled as valid consensus-declined cases. The proof returns
no partial state on failure. Full resulting row witness/state and actual
expected child header MuHash must match; then every actual child-own
ordinary signature is checked at its own header DAA but not applied as a
past-source transaction. Source signatures are genuinely recomputed;
selected-parent repeats script checks rather than trusting an external
cached verdict.

Public `SourceReceipt` fields: exact row and hash, accepted `Spend` vector
(ordinal/id/full hash, per-input actual spent records and digest and metering,
fee/storage/compute/transient, exact add/remove diff), declined vector
(original row/ordinal/id/full hash + typed reason), per-source fee and
mass components. `coinbase_diff(proof)`, `own_spends(proof)`,
`source_receipt(proof,i)`, `child_bound(proof)`, `at/rows/root/daa/state`
for integration with sealed header-context, coinbase reward, sequence
and state modules. All branch states remain immutable; caller cannot
supply a pre-approved script result or fake accepted list.

Bounded native v0 Schnorr P2PK supports up to 128 actual canonical one-push
inputs, actual shared transaction digest over all populated inputs and
each input index; full signature and exact per-input 100001/109999 unit
cost. Actual ordinary transactions in these source corpora all have one
input; the extra synthetic two-input fixture uses existing public archive
signatures without generating any and demonstrates the changed shared
digest and real verification rejection only. No signed multi-input
positive claim. Noncanonical push variants which could be valid upstream
are conservatively unsupported rather than falsely declined. v0
non-native/gas/covenants, other script classes, arbitrary nonzero
locktimes, unknown output versions and old-era activation rules remain
outside scope. Local bound 512 UTXO records and 1 MiB rows per rooted
witness; actual current fixture maximum239. Full block/DAG consensus,
coinbase subsidy/reward verification, KIP-21 lane sequence, DAA/PMT and
PoW acceptance, live state, persistence and generic unauthenticated
archive import are distinct. The companion `archive-context-windows`
sealed context and block-agent sequence/reward composition establish
additional independent checks, not claimed by this module alone.

## Genuine actual later archive evidence

The source generator reconstructs all original prior selected states and
every old header root through each investigated boundary, checks canonical
immutable source header and original body Merkle identities, public original
scripts/digest, exact current custom context, same-source batch ordering,
all later accepted state roots and every own original transaction. Every
actual later Custom frame also independently matches native-verified
`archive-context-windows/source-receipt.json` row hash, ordered mergeset,
selected parent, DAA and declared root.

| Corpus | Real later target frames | Accepted ordinary evaluations | Declined | Own ordinary evaluations |
|---|---|---:|---:|---:|
| Custom450 | 213–221 (9) | 18 | 0 | 9 |
| Goref1060 | 211–220 (10) | 72 | 0 | 35 |

These are evaluation counts over distinct branched frames, **not counts of
unique network transactions**. Actual source data in this bounded range has
no declined ordinary candidates. An independent scan through later Custom
row622 (prior old UTXO capacity1024 exceeded there) found no missing-input
or immature source decline. The two private incomplete-view diagnostics
exercise actual missing-outpoint classification using original source
bodies and deliberately absent state (not a real rooted archive decline or
an acceptance proof). Selected failure receives explicit refusal and
unsupported crypto/context errors remain fail-closed.

Selected actual final rows:
- Custom221: 224 UTXOs, five accepted ordinary within this frame, total
  fee7, storage0/compute10180/transient6320. Original root
  `c07c545a01c78102e6c900942990972f47868b17b09d91407871f6b32d16df59`.
- Goref220: 239 UTXOs, eleven accepted ordinary within this frame, total
  fee16, storage0/compute22396/transient13904. Original root
  `054bf4e42cca6e1210b1df4956b8481be3a863cb14e6e3fd29516bb6ff1167a8`.

The source-only `source-receipt.json` includes every complete actual
starter and later resulting UTXO row list, exact row/root/selected/source
ordered roster, source identities, coinbase outputs, original accepted
identities and per-input digest/spent data, per-source fees/masses,
declined records and own scripts. It is public original fixture evidence,
not user data or generated payment authorization. Native tests execute
all later branched proofs against actual original data independently from
the generator's expected values. VM tests are lightweight real original
signature/context diagnostics and fail-closed supported decline and binding
gates; no claim of 200-row full prestate proof in bounded VM.

## Reproduction

`python3 generate_vectors.py --check` recomputes fixture source from exact
pinned archive SHA, actual normalized params, verified earlier independent
public signature/hash/DAA/UTXO oracle functions and source window context
receipt cross-check. It reads but does not modify prior modules. Stage
previous source-only dependencies with pinned Blood and clang-19 via
`TMPDIR=/disk/path bash test.sh --native`; full native branched replay is
separated from the lighter VM diagnostics. See `verification.log` for
actual test totals.

Final observed: check/lint zero findings, VM **12/12**, native **14/14**,
both complete actual native branch proofs passed. Separate direct VM full
Custom later replay probe refused at 67,108,864-byte work cap, zero
executed/passed; retained `vm-full-probe.log` and not counted. Source-only
fixture regeneration and shell syntax checked.

Pinned source provenance:
- Rust source `consensus/src/pipeline/virtual_processor/utxo_validation.rs`
  SHA256 dc018541a13ddf7f06eaae96d6f427eff57d3ab63302cfab3fc5bbbcd8bcd2a0
- Rust source `testing/integration/src/consensus_integration_tests.rs`
  SHA256 e285030fa4a016de54ad62dbd2b93f3482e4ad3f459319898bc8d0aafd4bcab4
- Rust `consensus/core/src/config/params.rs`
  SHA256 dde48b628f602de112eb999285901257347f74f7c3811caa8e8eb016e2ded233
- Rust `consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs`
  SHA256 8e6f22b0f0280df9c3baad39654e3ce15c0b25cc5a97b720add1bbdc721e6786
- Independent native context source receipt
  `archive-context-windows/source-receipt.json`
  SHA256 f9a979ba652f1972ac7eb6bea7d4c3c2e31a3d79c073c3f14b96fef8165ec1c4
  at the time of this verification; only required exact original row facts
  are checked by this extension's generator.

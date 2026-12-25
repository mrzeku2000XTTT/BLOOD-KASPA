# Pinned consensus profile, activation and typed context adapter

Rusty Kaspa v2.3.0, commit 2607c4629fe3eddad4e957247c6955358fc96e04;
Blood 0.0.22. This new package composes the prior consensus parameter
table, sealed archived header-context authority/numeric windows, actual
header hash and fixed immutable proof implementation, and transaction
isolation shape validator. It adds profile-safe dispatch and an exact
higher-parent reconstruction guard. No prior source edits, no mining or
nonce search, live admission, networking, signing, transaction creation,
funds or complete current consensus claim.

## Crucial distinction: Crescendo history is not a Toccata schedule

The pinned **Crescendo** activation DAA is 110,165,000 Mainnet,
88,657,000 TN10. Historical blockrate (subsidy timing) is 1 BPS before
the threshold and 10 BPS at/after, inclusive. Devnet/Simnet defaults
always use 10 BPS. But pinned ConsensusServices::new passes *current
fixed configuration* to SampledWindowManager, GHOSTDAG and depth
managers, not a per-header old-rate fork. Only bps_history is separately
fed into CoinbaseManager here. This adapter returns the explicit
historical rate and fixed current window service rules separately; it
does **not** assume current windows validate old pre-Crescendo history.

Pinned parameters explicitly reject a separate toccata_activation
override. Current header version is 2, transaction versions 0 and 1
are typed legacy/Toccata-version feature branches. These are *current
release fields*, not a fabricated Toccata activation score. Current
isolation rejects version1 header as wrong header version even if
one can hash it; no historical admission claim. Post-Toccata first-direct-
parent selected-parent order is a **chain-qualification** rule in
virtual UTXO validation, not ordinary header isolation. Explicit order
check is reported separately and never proves chain qualification.

## Profile and header APIs

Namespace kaspa.profile_context:

- Profile enum Mainnet, Testnet10, Devnet, Simnet, ArchiveCustomPruning,
  ArchiveGoReference. params(p) returns an owned exact pinned default
  Params or complete source-fixture override table; actual archived
  overrides have 1 BPS, always-active custom historical rule, skip-PoW
  true, max level254, custom K20/DAA32/min16/PMT27, GoReference
  K124/DAA661/min150/PMT27, sample2/10, distinct depth/tolerance,
  cap81 direct parents, storage mass parameter10000 and maturity200.
  No accidental reuse of default TN10/current 10 BPS constants.
- policy(p,daa) returns ProfileSnapshot including exact Params, actual
  typed Window Rules, historical BPS vs configured current service
  BPS, rate-era/activation, current header and tx versions and explicit
  false configurable_toccata_activation. Caller cannot set a raw
  invented Toccata fork through the profile.
- inspect_header(p,HeaderInput{id,preimage},scenario_clock_ms) hashes
  original canonical bytes, classifies actual header version/genesis
  and delegates real pinned isolation/proof using typed profile
  limits. Distinguishes actual isolation result from configured
  skip-PoW diagnostic, measured supplied proof level, missing
  predecessor context, historical-rules-unavailable and Mainnet's
  checkpoint import requirement. Both actual DAA/PMT and indirect-parent
  context checks remain false for an isolated header; a valid proof
  is not a complete current header result. Supplied scenario clock is
  not authenticated historical wallclock. No current chain/live
  admission flag is ever true.
- check_tx_shape(p,daa,tx) maps exact selected profile's limits to the
  existing typed transaction validator. Reports v0 legacy vs v1
  Toccata-version field handling and explicitly current-release-only,
  historical-context-unavailable or explicit archive-override scope.
  No script, accepted-state, fee, contextual maturity, independent
  Toccata activation or accepted transaction result. Synthetic controls
  demonstrate commit and lane/gas shape, and custom K20 output cap22
  vs GoReference K124 cap126. Actual public custom v1 coinbase at DAA0
  and row212 ordinary v0 shape witnesses both pass explicit archive
  override rules; this is not a general historical version schedule.

## Exact higher-parent and historic archived typed context

check_complete_parent_levels(p,input,measured_levels) is a reusable
pure structural checker on a **complete unpruned configured genesis-
rooted graph** of canonical original header preimages. All direct
ancestors must be present in prior rows, unique identities and antichain
parents, exact configured genesis root, no historic Mainnet checkpoint
fabrication. The caller must independently authenticate supplied
proof levels (this function alone only proves equality conditional on
those levels). At each level take actual direct parent if its measured
level covers L, else its verified prior compressed level-L parents or
implicit genesis; remove only strict ancestors via the complete
bit-packed relation; compare actual expanded cardinality and set,
retaining direct order and omitting higher singleton genesis arrays.
Reject missing/extra levels, duplicate parent, malformed topology or
incorrect higher parent set. This is a complete unpruned graph rule;
does not presume absent pruned reachability references.

bind_known_archive(profile,input,expected_pin,scenario_clock) accepts
only independently pinned exact original public fixture prefixes
(custom 6/40 rows after genesis; GoReference1060 6 and no-tx13).
A caller-invented/self-computed pin or wrong profile fails closed.
It reuses prior archive header/context authority to derive canonical
topology, actual GHOSTDAG work/score, DAA and PMT windows/expected bits,
pruning and scenario-time checks, then measures every original fixed
proof and recomputes **exact** higher-level parents. This adds a more
stringent level check than ancestry alone; proof target failures in
these archives are kept as actual diagnostics, never live success.
archive_report(a,row,scope) returns typed policy, numeric report,
actual original fixed proof, derived higher-parent sets and explicit
order-only result. Archive roots are not UTXO/ordinary-transaction
acceptance; live_admission_allowed and chain_qualification_proven
always false. The selected-parent first order requested case is
deliberately separate from ordinary context.

## Actual public evidence and fail-closed current context

Five original complete public TN10 getBlocks source headers independently
canonical hash and fixed proof verified, all after Crescendo and all
isolation-success under TN10 version2/limits. This archive subset does
not contain genuine complete predecessors and inherited DAA/PMT
windows. Each reports CurrentPredecessorHistoryMissing, no contextual
or higher-parent pass. The separate per-hash REST projection omits
original parent data and fails original hash identity; it is not
promoted to real header. All four genuine configured genesis identities
checked; Mainnet checkpoint explicitly needs import, not empty state.
Rehashed legacy-version negative is rejected by current version rule
before proof; no original nonce changed/searched.

Archive prefixes are independently reconstructed in Python from
pinned public headers using standard BLAKE2b canonical identities,
fixed original proof/levels via vetted independent cSHAKE oracle,
set ancestry and work/score/selected-parent ordering, independent
sampled windows and actual numeric target/PMT, exact compressed parent
sets. Known commitment SHA256 binds original canonical source sequence,
profile and exact size; checksum is not an external issuer attestation.
All public source fixture identities and provenance recorded.

## Reproduce offline

    python3 generate.py --check
    python3 run_tests.py /path/to/blood vm
    python3 run_tests.py /path/to/blood native

30/30 VM and 32/32 native, no failed/skipped/refused; compiler check
and zero lint findings. VM checks actual two smaller complete archived
prefixes including higher-level parent matching, all five complete TN10
proof-only headers, incomplete source/unknown/wrong profile pin and
wrong level controls, default genesis/profile/Crescendo boundary and
typed tx shapes. Native additionally checks complete source custom40
(including multi-member higher levels and actual DAA retargets) and
GoReference13, each source row's original fixed proof and complete DAA/
PMT and exact level evidence. Larger fixtures explicitly native-only.
Runner stages unchanged existing archive-header-context,
consensus-params-activation and transaction-validation packages with
source byte hashes. No current predecessor authority is invented.

Primary pinned sources:
[Params and fork helpers](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/params.rs),
[service parameter wiring](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/consensus/services.rs),
[header isolation](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs),
[parents builder](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/parents_builder.rs),
[indirect set checks](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/header_processor/post_pow_validation.rs),
[chain-qualification order](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/virtual_processor/utxo_validation.rs),
[transaction version checks](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/transaction_validator/tx_validation_in_isolation.rs).

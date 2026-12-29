# BK-SKY-LIVE-ACCEPT-ORACLE-002: evidence schema and verifier specification v1

Status: SOURCE-ONLY PROPOSAL / HOLD. This describes future sanitized receipts and a fail-closed, independent verifier; it is not a collector, production edit, run authorization or sync claim. Depends on #265 corrected head 49fd1c9b0be95f6703e65310f89502211957c398, still draft/review pending. Actual collection/reopen producers and qualified scope are missing.

## Receipt envelope
Every record MUST include schema version, run ID, intended network/genesis, Blood and reference revisions/build IDs, collector identity/version, source class and method, sequence and capture interval with clock/units, encoding, digest algorithm and raw-evidence digest. Bind each field to its source. Unknown provenance, source support or ambiguous encoding is HOLD; a digest links integrity, not authenticity.

Preserve raw evidence privately; publish only a sanitized receipt and opaque local join tokens. Never publish addresses, paths, credentials or raw telemetry. Record the binding method, not just matching labels. Fixture, replay, substituted or copied fields cannot be a positive live receipt.

## Required joined records
Peer/intake: network, actual connected peer incarnation and route/session tokens, connection/receipt interval, negotiation and retained protocol validation, original candidate hash, nonempty full typed body, received bytes/digest and independently computed hash/body binding. The same actual route must deliver the candidate. Route correlation is not cryptographic remote identity authentication.

Owner transition: same opened physical owner token, before/after generation IDs and atomic commit evidence; candidate hash and status, selected parent, ordered mergeset/chain membership, actual accepted-past effects, UTXO commitment/root and SMT/virtual generation with canonical encoding. Distinguish HeaderOnly, UTXOPendingVerification, valid body/UTXO and virtual commit. Do not infer every candidate transaction is accepted-past or that the candidate is the virtual sink.

Reopen: evidence of actual closure then new open of that durable owner, same generation lineage and exact post-commit values read back. A cache-only, empty, partial, stale or different-owner readback is not durability. Sequence the intake, before, commit, closure, reopen and RPC records; deny mixed runs, sessions, owners or generations.

RPC/reference: actual method, options, response/error and gate inputs from current reopened lineage: last verified generation, sink/hash and sink timestamp, clock and threshold, connected peer and network policy, IBD state. Compare same-network state and option semantics to an independently active pinned Rust reference, with source/encoding/mapping and observation interval recorded; unavailable or ambiguous mapping is HOLD, never guessed.

Pinned Rust 2607c4629fe3eddad4e957247c6955358fc96e04: rule_engine.rs requires connectivity AND near-sync; Mainnet/Testnet require peers. Near-sync uses the strict sink-time inequality unix_now() < sink_timestamp.saturating_add(expected_difficulty_window_duration_in_milliseconds() / 4). GetInfo/GetServerInfo use this predicate; GetSyncStatus additionally excludes transitional IBD. Record each method and option independently. These are source facts, not current observations.

## Logical schema
Kinds: intake, before, after, closure, reopen, RPC and reference. Each has one envelope and a nonempty unique record ID. IDs are opaque strings; sequence is a nonnegative integer; hashes are algorithm-tagged fixed-length bytes; timestamps carry explicit width, units and clock. Options distinguish absent, null and value. Duplicate IDs/fields, unsupported versions, malformed values or conflicting cardinalities are rejected, not defaulted.

## Verifier decisions
Verify raw evidence and canonical encodings independently; validate envelope, provenance, time ordering and all joins before evaluating state. Report progress and sync separately as PASS, HOLD or FAIL with reason codes, record IDs and exact source/encoding mappings. Missing, inaccessible or unsupported evidence is HOLD. A demonstrated contradiction is FAIL. Neither is PASS.

Progress PASS requires a real intended-network peer, full typed candidate, final valid status, candidate-bound transition in an advancing atomic virtual generation, and exact durable reopen from the same owner. It proves only that progress; it is not a full-sync decision. Header-only, pending, invalid or uncommitted body cannot pass.

Sync PASS additionally requires qualified current same-generation RPC/gate evidence, actual connected peer under intended policy, strictly recent sink, nontransitional IBD and independently active original-reference comparison demonstrating catch-up under a documented source-specific mapping. A synced bit, one advancing block, or equal copied fields alone cannot pass. If catch-up equivalence cannot be established, HOLD.

## Mandatory refusal cases
Wrong network/peer/session or replayed receipt, body/hash mismatch, invalid block, mismatched parent/mergeset/root/effects, mixed owner or generation, partial commit and changed/old reopen: no progress PASS. Proven contradictions are FAIL; missing joins or observations are HOLD. HeaderOnly or UTXOPendingVerification cannot stand in for a final valid state.

No connected peer under policy, stale/missing sink time, stale RPC generation, transitional IBD, missing original reference or option mismatch: no sync PASS. Verify strict boundary equality as not near-synced; distinguish known false gate from absent input. A positive RPC bit contradicting demonstrated false inputs is FAIL.

No collector or verifier implementation, comparisons, tests, staging, compilation or peer connection are performed here. Refusal cases are requirements, not executed results. This proposal grants no launch or current authority; existing holds remain. No positive live-sync claim.

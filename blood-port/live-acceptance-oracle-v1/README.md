# BK-SKY-LIVE-ACCEPT-ORACLE-001: observation contract v1

Status: SOURCE-ONLY PROPOSAL / HOLD. This is a verifier contract, not a collector, production change, test result, or synchronization claim. It does not edit #219, Ivy's IBD work, Bob's transport/consensus/physical owner, or the #256 qualification lane.

## Scope and provenance
Evidence must join one actual nonempty intended-network peer, a full typed accepted block, the resulting durable virtual generation, its reopen, and RPC. Genesis, no-op, synthetic, offline fixtures and copied logs are baseline only, never live proof.

Review snapshot: Blood-Kaspa main abff767ae56acfe547f87ae3ba2ea6b1c1524865. Rust reference 2607c4629fe3eddad4e957247c6955358fc96e04 (v2.3.0), pinned by blood-port/typed-peer-body-wire-source-only-v1/SOURCE-PLAN.json. Record eventual binary and evidence-source heads anew; this snapshot does not qualify them.

Baselines: blood-port/stable-trusted-catchup-review/README.md describes body commit to UTXOPendingVerification, not UTXOValid or virtual processing. blood-port/pruning-finality-status-rust-differential/README.md and finality.rs identify status and pruning context. blood-port/archive-dynamic-joint-rpc-acceptance/ACCEPTANCE-ORACLE.json is an offline fixture, not a live response.

Original Rust source anchors at the pinned revision: consensus/core/src/blockstatus.rs, consensus/src/pipeline/body_processor/processor.rs, consensus/src/pipeline/virtual_processor/processor.rs, and consensus/src/processes/block_depth.rs. These anchors are not a completed cross-implementation comparison.

## Required evidence envelope
Every observation carries schema version, run ID, intended network/genesis identity, exact Blood and Rust revisions/build IDs, collection method and source class, sequence/time bounds, and raw-record digest. Preserve raw data privately; publish a sanitized receipt. Use qualified read-only observations, not assertions or substituted fixtures. Unknown provenance is HOLD.

Join records by one run, current peer incarnation and route/session, original candidate hash, opened physical owner and generation lineage. Opaque local tokens may identify them; do not publish addresses, private paths, credentials or raw telemetry. Record the binding method, not just matching labels. Reject cross-run, replacement-peer, stale-session and cross-owner joins.

Peer/intake: record negotiated network, actual peer incarnation and route, freshness interval, received bytes or digest, original candidate hash, nonempty typed body and independent hash/body binding. Show receipt on the same live route. A socket, header, local injection or replay alone is insufficient. Route/incarnation correlation is not cryptographic remote identity authentication; distinguish retained protocol and receipt validation from any stronger claim. Record header-only, pending, body and UTXO-valid status separately from virtual commit and catch-up. Identify actual selected-parent/mergeset or chain membership, block status, virtual lineage and exact included accepted effects; do not require or invent acceptance of every candidate transaction.

Owner/state: capture coherent before and after snapshots from the same opened owner: generation, candidate hash/status, selected parent, ordered mergeset, canonical UTXO commitment/root, acceptance data and SMT/virtual generation, with encoding and source. Bind the actual transition and atomic commit to the candidate; do not assume candidate equals virtual sink. Do not join independently sampled fields from different generations.

Reopen: record closure and a new open of the same durable owner, then read back committed generation and corresponding values. Require exact canonical after/reopened values and lineage; cache-only, partial, empty, different-owner or stale data is not durable proof. RPC: capture the actual response and gate inputs from the same current generation: last verified generation, sink/hash and sink timestamp, actual connected peer under configured network policy, nontransitional IBD and original option semantics. Bind them to the reopened owner and peer. Missing or stale inputs are HOLD; a synced bit alone is not acceptance. One advancing valid block is progress, not necessarily full sync.

## Independent verifier decision
PASS requires every binding above, a genuine nonempty peer block accepted into an advancing committed generation, exact durable reopen and a current RPC gate honestly reflecting that state. Independently verify raw evidence and canonical encodings, not an operator summary. Missing collectors, fields, mappings or ambiguous lineage yield HOLD; a demonstrated contradiction yields FAIL. This proposal has no observed PASS.

Compare the same network, block and state with pinned Rust read-only observables where available: original hash, status meaning, selected parent/mergeset, acceptance and UTXO commitment, virtual state and RPC gate. Record each source, canonical encoding, mapping and result. Do not invent equivalence between implementation-specific values; unmapped or unavailable fields are explicit gaps and HOLD. Rust fixture outputs and genesis constants cannot substitute for a current observation.

## Negative matrix (future verifier checks)
Wrong network, peer incarnation, route, session or replayed receipt: reject the join. HeaderOnly, pending, malformed/invalid block or body/hash mismatch: no acceptance. Valid body without effects/virtual commit: no PASS. Stale generation, mismatched parent/mergeset/root/acceptance, mixed owner or partial commit: no PASS. Restart with old, missing, changed or different-owner data: no PASS. Peerless or transitional IBD, stale/mismatched RPC generation or option mismatch: no synced acceptance. Missing evidence is HOLD; a proven contradiction is FAIL.

## Unrun and open
Collection, comparisons, negative cases, staging, compilation, lint, VM/native tests and peer connection are UNRUN. Qualified collection scope, evidence-source authentication, atomic owner readback, production exposure of fields, Rust mapping and current RPC option semantics remain to be established. Existing project holds remain in force. No positive live-sync claim.
## Pinned Rust RPC observations (source only)

At Rust 2607c4629fe3eddad4e957247c6955358fc96e04, rpc/service/src/service.rs implements GetInfo and GetSyncStatus differently. GetInfo.is_synced uses is_sink_recent_and_connected(sink_daa_score_timestamp). GetSyncStatus additionally requires !async_is_consensus_in_transitional_ibd_state(). Record the method and exact inputs separately; do not equate their booleans or use either alone as proof of Blood acceptance. The Blood live gate above is a proposed stricter verifier requirement, not a claim that these Rust RPCs expose a durable generation binding.

GetBlock calls async_get_block_even_if_header_only(request.hash) and passes request.include_transactions to both converter flags. A successful response alone does not prove a full accepted body or committed virtual effect. Record the hash, method, option, returned data and independently qualified status/commit evidence; do not compare omitted data as present. GetVirtualChainFromBlockV2 rejects transitional IBD and defaults absent data_verbosity_level to Full. Preserve the actual option and response/error in comparisons. These are source mappings, not runtime observations; other RPC option mappings remain unqualified.


Pinned original parity: Rust 2607c4629fe3eddad4e957247c6955358fc96e04, protocol/mining/src/rule_engine.rs: is_sink_recent_and_connected requires sufficient connectivity AND is_nearly_synced. Mainnet and Testnet require hub.has_peers(); other network types permit no peers. The near-sync predicate is strict: unix_now() < sink_timestamp.saturating_add(expected_difficulty_window_duration_in_milliseconds() / 4). Record the network policy, clock, timestamp, threshold and missing/error outcomes; unavailable inputs are HOLD. GetInfo and GetServerInfo use this predicate; GetSyncStatus also requires nontransitional IBD. Compare with an independently active original reference, not a copied bit. These are source mappings, not live observations.

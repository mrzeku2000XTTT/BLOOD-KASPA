# Header/body-bound active sequence commitment joins

This source-only integration connects two existing Blood owners without creating another runtime. It joins the header-bound typed covenant/body diagnostic and the actual active-sequence state evaluator.

Previously generic sequence source records accepted caller-supplied transaction IDs, lanes, version, block identity, work and miner payload. The archive-specific replay has its own binding mechanisms, but the general canonical header/body diagnostic has no connection to the active sequence evaluator. This extension takes the opaque content-bound header/body object from the existing diagnostic and derives those source fields directly. It does not change the earlier archive replay or replace any upstream proof.

- A caller supplies strictly increasing transaction ordinals, selected-source role and candidate merge-source order. The original body parser recovers typed transactions, including full v1 covenant bindings. Body membership is checked by header hash and full transaction Merkle root. The existing typed identity owner computes each actual transaction ID (including the v1 PayloadDigest/TransactionRest/TransactionV1Id path), version and lane. The original coinbase payload and source header blue-work feed the existing miner-payload leaf implementation.
- Candidate sequence preview requires the branch tip to be the first source and actually a direct parent in the child header. Empty/oversized source sets, invalid or duplicate ordinals, duplicate/self source and wrong coinbase roles refuse. It invokes existing active-sequence advance, including sequence Merkle branches and collapsed-node SMT hashing, then compares exactly with the child header's declared sequence commitment. No replacement hash functions are introduced.
- This is an explicit preview under assumed KIP-21 semantics. It verifies content consistency **only**. Correct GHOSTDAG order, activation, PoW, accepted transaction selection and accepted-past UTXO authority must still be established independently. A matching candidate returns no current authority, admits no block, writes no state, never signs, and does not imply that arbitrary source sets are valid. Branch snapshots are diagnostic calculations usable for another preview.

## Original archived evidence and controls

Checked-in fixtures are deterministic from Rusty Kaspa v2.3.0 commit 2607c4629fe3eddad4e957247c6955358fc96e04 and the existing independent source receipts:

* 13 actual source blocks (original Custom450 archive rows 0–11 and 212) with original header IDs and complete bodies. Row212 includes its actual ordinary signed transaction, whose typed identity and lane are projected without signing or claiming execution.
* 11 child sequence commitments in real forked history; six are multi-source merges (24 total source appearances). The final row11 commitment is b7a1917a92bb3d859b5a9848df1690cbbee3bb8b0347554718be79e7636f2dd9. The archive deliberately skips PoW; accepted ordinals and source order are supplied by the existing independent historical receipt, not inferred by this new component.
* One independent synthetic covenant-bearing v1 source from the prior body oracle demonstrates actual nested typed v1 ID hashing; it is not a mined covenant transaction. Payload leaves and projected transaction IDs match the separately pinned Python BLAKE3 fixture oracle and independently serialized originals.
* Wrong/stale body, invalid ordinals, missing/reordered merge members, repeated/self source and wrong selected source all refuse.

Run from the repository root after obtaining the pinned upstream source and verified native Blood 0.0.22 compiler:

    python3 blood-port/header-bound-sequence-join/verify.py --rust /path/to/rusty-kaspa --blood /absolute/path/to/blood --receipt /tmp/join-verification.json --isolate

The optional --isolate flag requires Linux user/network namespaces, and the recorded verification used it. Stage checks source pins and the previous complete staged-source ledger before adding the dependency and new source. Existing source files remain unchanged. The retained lint advice concerns the prior FinalityReview type; the extension adds no known lint finding.

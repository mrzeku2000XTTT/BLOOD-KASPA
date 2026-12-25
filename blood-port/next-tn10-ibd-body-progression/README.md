# Native Blood TN10 IBD block-body request progression: bounded raw capture

This closes an exact raw wire integration gap after independently validated
headers in Kaspa's IBD flow. The existing Blood IBD session already does
a bounded single ordinary body batch and prior delivery driver can correlate
one outstanding full/split body at a time; neither is this capture of
multiple full ordered raw request lists and exact observed wire records.
This module does NOT implement independent header/body consensus, signatures,
script rules, covenants, UTXO validation, storage, a real peer connection,
public current data acquisition, or admission. The full native rewrite
North Star and parity register remain open.

## Pinned source semantics (TN10, v2.3.0)

Official Rusty Kaspa commit 2607c4629fe3eddad4e957247c6955358fc96e04.
Thirteen exact Git-object hashes in VECTORS.json, including official
protobuf schemas, IBD flow, reference body/full response handlers,
canonical hashing and Merkle implementation.

* protocol/flows/src/ibd/flow.rs::queue_block_processing_chunk requests
  locally identified missing body hashes in chunks of IBD_BATCH_SIZE=99,
  RequestBlockBodies field58 (repeated Hash field1). Ordinary path uses
  make_request with its nonzero incoming route ID. It dequeues precisely
  one BlockBody field57 per requested hash in request order. The receive
  timeout is 120s. There is **no Done message or credit** for this batch.
  It reconstructs an actual block with the already independently verified
  local header and validates/inserts via consensus. This package does not
  substitute a structural receipt for that consensus step.
* sync_missing_trusted_bodies_no_headers is separate: same ordered field58
  and 57 but blank route via make_message, relying on independently checked
  trusted headers/GHOSTDAG and full validation of bodies. Blank route in
  this receiver is only a structural trusted-body-mode capture label; it
  cannot provide that authority.
* v10/request_block_bodies.rs reads the requested hashes in exact order,
  fetches each body and echoes request_id as response_id. A BlockBody
  contains only repeated TransactionMessage field1: **there is no block
  hash transmitted in the body response**. Binding to the exact locally
  observed expected header's hash and committed full-transaction Merkle
  root is structural identity compatibility, not proof of the sender's
  returned block identity beyond that commitment.
* v10/request_ibd_blocks.rs is an independent full-block request:
  RequestIBDBlocks field26 (same repeated Hash list), IbdBlock field13.
  Correlate exact embedded canonical header/hash to the expected raw
  header and its independently recomputed body Merkle. Not the ordinary
  post-header body sync path. Kept as explicit full-block diagnostic.

The existing byte-pinned peer-message-stream, peer-sync-messages,
peer-header-transport and peer-block-body-transport exact source
decoders are reused. The two request lists have the same repeated Hash
nested shape as prior RequestRelayBlocks; use its exact canonical
encoder/decoder but enforce distinct outer field IDs. All expected header
witnesses are redecoded from exact nested raw header wire and their actual
hashes must equal each ordered request-list hash. No supplied trust bool.

## Genuine retained captures versus reconstructed archive

peer-sync-checkpoint/fixtures/genesis-capture.json stores the prior actual
checksum-pinned official isolated configured-genesis native reference's
full IbdBlock field13 response route23, and split BlockBody field57 route24.
This package retains both exact raw frames (hashes in VECTORS.json),
extracts actual nested genesis header from that full response and matches
the independent pinned public genesis wire/preimage/hash. Matching
requests are reconstructed with the original pinned protoc, not newly
captured outbound traffic. Both yield identical actual genesis coinbase
transaction canonical bytes/full hash/committed Merkle in native Blood.
No new reference or network connection in this package.

Original archived public TN10 three complete blocks (22 original
transactions) previously verified by peer-block-delivery-driver and
cli-replay/public-tn10-same-block:
8fd746...3860 (7 tx), 8573df...7b81 (14 tx), c994f1...a24b (1 tx).
That third's direct parents are the two prior original archive blocks.
Use immutable original source, independent canonical serialization and
keyed BLAKE2b identities, independent full transaction preimages/hashes
and ordered Merkle root. Protoc reconstructs exact illustrative request
and response envelopes. The Blood tests independently compare every
original full transaction hash and ID in sequence against archive
values (22 of each) as well as all exact header preimages and Merkle roots.
These are **not actual historical P2P captures**, not independently
admitted or current chain state, not proof of the complete missing-body
set, and not modified signatures or new payments. Only previously
verified supported non-covenant bodies used; the pinned body decoder
still refuses unsupported covenant-bearing or incomplete projections,
versions outside 0/1, oversized body/tx/inputs/outputs and malformed
wire fields. Coverage is a strict subset, not full activation parity.

A single explicitly fixed synthetic alternate-nonce header (same archived
transactions/Merkle root) demonstrates why split BlockBody has an ambiguous
order when two requested different header IDs commit exactly the same
root. No mining or proof-of-work search; assert different canonical header
hash. This capture conservatively refuses such equal roots in a split
request, and same-route root aliases across previous split batches, rather
than treating an accidental duplicate body as an independently identified
second block. That is a local review restriction, not a claim that two
real blocks with identical roots violate consensus. Full response mode
can disambiguate using embedded exact canonical header identities. The
fixed synthetic alternative is strictly non-admitted test data.

## API, semantics, local bounds

start(protocol, Mode, headers:[Vec<u8>], exact_request, now) returns opaque
Capture only after strict raw request/mode/route/ordered hash list/header
correlation. OrdinaryBodies requires nonzero route; TrustedBodies blank;
FullBlockDiagnostic nonzero. Only v10/v11. The caller must acquire
independent actual header/consensus prerequisites elsewhere; the pure
receiver cannot cause a network request or bypass those gates.
receive accepts one exact raw KaspadMessage after transport envelope
decoding, checks response ID and no request ID, body/full kind, current
expected ordered commitment, and increments exactly one body. Duplicate
requested IDs, duplicate/stale body with different expected root,
future-body order, wrong full exact header, wrong root/route, empty or
malformed responses, premature next batch and missing/extra response
fail closed. With distinct roots, repeated body bytes in a wrong position
are rejected; split equal-root ambiguity is refused as described above.
Completion is implicit at requested count, not a Done or ACK; any extra
response without next observed exact request fails. next_batch requires
previous complete response count, binds a new exact list and supports
ordinary same-route progression without accepting stale distinct-root
payloads. Each request/response retains exact directional records and
monotonic evidence timestamps. finish only after complete batch(es), an
opaque structural Observation, never an authenticated body or consensus
state. Link records include ordered expected header witness/hash/raw
header, exact decoded BodyWitness, mode/route and response-record index.

Local caps: 99 expected items per batch, 8 batches, 1024 records, 2 MiB
maximum received packet and sum of retained raw source header bytes and
request/response bytes, 2 MiB aggregate canonical header and transaction
preimages, 4096 tx total, 120s idle and 900s total monotonic span. These
are conservative logical capture limits, not consensus or complete
protocol/peak allocation limits. Existing decoder additionally bounds
2 MiB per body, 128 transactions/body, 1 MiB canonical body and per-tx
limits. No general stream allocation or public live-data rate promise.

## Reproduce

Run python verify.py --blood /path/to/blood --upstream /path/to/rusty-kaspa
--verify-vectors --receipt /path/to/receipt.json with Blood 0.0.22 and
native compiler available. Regenerates exact pinned protobuf fixtures
without network, verifies all 13 prior body dependency snapshot mappings
and staged source identities, and executes check, lint, VM and native
release tests in a small separate workspace. No daemon/download is needed.
See VERIFICATION.json and SHA256SUMS for actual execution and exact output.

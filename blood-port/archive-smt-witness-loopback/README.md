# Actual isolated native archived KIP21 SMT witness transport

Dedicated Blood native producer and consumer on one local h2c bidirectional
stream. Exact original Custom450 archival point206 metadata/lane witness
previously independently reconstructed from original accepted sequence
state. It is actually sent and received by the isolated local roles here;
it is **not** original historical peer capture, a public/current network
connection, or authorized current state import.

Both roles independently receive the exact previously pinned original
canonical source and a compact proof/UTXO subset of the earlier actual456
isolated archive capture. Those inputs **exclude** complete SMT payloads.
The producer alone reads the original reconstructed SMT wire witness
fixture from a distinct file. The consumer must request and actually receive
the payload to verify it. The compact proof itself does not contain true
inactivity shortcut row3; original complete source ancestry is required.
Both preparations verify the actual prior compact proof and derive the
weighted selected parent203 and true shortcut3 via the prior full original
geometry, including its 66 selected-chain links. No current trust is assumed.

## Wire and incremental receiver

* Exact KIP21 v11 RequestPruningPointSmtState field59, request/response IDs
  zero, naming original archival point206.
* Exact original reconstructed SmtMetadata field60 and SmtLaneChunk field61.
* Existing native SMT core checks sequence metadata as it arrives and then
  lane proof, active lane score, complete aggregate root and sequence.
  A single original lane and proof sample completes with one chunk and
  zero ACKs; no Done message is fabricated. Continuation for a larger
  multi-chunk original witness is outside this exact bounded fixture.
* At completion the existing archived received compact/UTXO state-link
  verifies original state again with complete source shortcut ancestry.
  The actual received bytes exactly reconstruct the prior verified
  archive snapshot pin. The earlier actual UTXO capture stays separate
  from this new actual SMT local transfer.
* Actual independent schema/protoc expected application transcript:
  `b91fdab1e5d8b133f42fe12ae4a5ff8e9e79d96fc1f6b114e1d3d1d744d48006`.
  SMT wire pin
  `da61c8d87c5de8787d84f8f4a834c95a0dbc58b39d74adaf97cd882bece2b66c`.
  Point root+sequence and original KIP21 root are from the original
  independently verified archive. Correct selected shortcut is not
  inferred from a caller-supplied header score.

## Native APIs for same-process composition

* `kaspa.archive_smt_wire.prepare(data,prior_binary)` and
  `prepare_delivered(data,proof_frames,utxo_frames)` return a sealed
  prior context, binding the actual original compact proof and UTXO bytes
  to its exact source roster/digests. This lets a later combined IBD flow
  use its actual received proof/UTXO partition directly.
* `start(Prepared,now)` returns `Result<Started,Error>` with native SMT
  `state` and request. `consume(mut state,raw,now)` checks incremental
  cryptography, returning `Result<Option<Envelope>,Error>`; this original
  positive fixture returns no continuation and reaches `.Done`.
  `review`, `report`, `review_frames`, `state_review` give read-only
  archived evidence. `crypto_failure` reports underlying core error.
* `new_server(Prepared,producer_fixture)` verifies the original source
  fixture before producing an opaque sender. `serve_request(mut producer,
  envelope)` returns exactly the two positive responses and will not
  accept wrong point or duplicate requests. `server_done` checks completion.
  `negative_lane_fixture` is only the already pinned known altered
  reconstructed fixture, used by the explicit native test tamper role,
  never positive producer output.
* Wrong-point native request is refused before any SMT response. The test-only
  altered lane is sent over the actual isolated h2c stream and must be rejected
  by the consumer's existing crypto core as ProofMismatch before any byte-pin
  acceptance or successful review.

The independent native capture harness uses separate role directories, literal
127.0.0.1 only in new loopback-only network and PID namespaces, checks the
network isolation before and after, and confirms exact requests independently
from producer logs. The reconstructed metadata/chunk bytes must not appear
complete in the consumer binary or input files. No remote service, actual
mainnet/testnet peer, or funds are involved. No existing archived proof
or state authority source is modified.

## Reproduction

Use pinned Blood 0.0.22 and verified native Clang/LLD, independent protoc,
local network namespace support and a workspace TMPDIR. Exact previous
source manifests and prior actual capture/checkpoints must be restored.

```sh
python generate.py
python verify.py --blood /path/to/blood
python verify.py --blood /path/to/blood --native \
  --receipt /path/to/VERIFICATION.json --capture /path/to/ACTUAL-ARCHIVE-SMT.json
```

Native test source uses the previously verified source-only h2c runtime and
exact original KIP21 crypto/sequence primitives. The two roles' source and
stage manifests and independent original protobuf fixtures are pinned.

## Verified actual native outcome

* Positive: request59, received60, received61; all three actual protobuf
  messages independently decode/re-encode identically. Actual sender and
  receiver transcript matches the exact independent fixture; prior original
  selected parent/shortcut, UTXO, SMT root and final sequence cryptography pass.
* Actual deliberately altered original lane: request59, received60,
  received61. Existing cryptographic core rejects **ProofMismatch** and
  produces no review.
* Actual wrong point: one sent/observed request59, zero responses, no review.
* Three independent native actor pairs were bound to loopback-only network
  namespaces and the dedicated lab handshake. No public network.

Actual positive capture: `ACTUAL-ARCHIVE-SMT.json` SHA
`0d57700a9a424fa5c245f5f3466ee72898ccd1a1171ab62c1510463e543889c9`.
`VERIFICATION.json` records all three actual cases, isolation, native binary
hashes, previous exact source/stage ledger pins, independent protobuf tests,
and the consumer input/binary exclusion check.

VM2/2 and native2/2 pure common tests, three external privacy denials,
all three packages checked and linted with zero findings. Both actual
native binaries built and all three isolated cases completed.

# Offline typed Kaspa sync payloads and selected-chain locator witness

This standalone capability-free Blood package handles **six exact nested protobuf payload types** shared by pinned protocol v10/v11, and a bounded offline selected-parent locator builder plus one-response correlation witness. It has no sockets, delivery, live peers, RPC, signing, broadcast or network access. It does not implement full IBD or block sync.

The earlier `peer-message-stream` package covers `KaspadMessage` outer envelopes, route fields and uncompressed record transport boundaries. This package exposes payload field IDs and separately encodes/decodes the nested typed body. Composing the two APIs does not imply the node can operate.

## Pinned source and field inventory

Archived Rusty Kaspa 2.3.0 [P2P message envelope](../../protocol/p2p/proto/messages.proto), [payload schema](../../protocol/p2p/proto/p2p.proto), [message conversion](../../protocol/p2p/src/convert/messages.rs), [hash conversion](../../protocol/p2p/src/convert/hash.rs) and [Hash width](../../crypto/hashes/src/lib.rs). [v11 registration](../../protocol/flows/src/v11/mod.rs) uses v10 register_flows with chunked IBD enabled. The relevant shared flow registrations are in [v10 mod.rs](../../protocol/flows/src/v10/mod.rs).

| Payload type | KaspadMessage field | Nested fields implemented |
|---|---:|---|
| BlockLocator | 5 | repeated Hash (1), preserves order and repeat entries |
| RequestRelayBlocks | 10 | repeated Hash (1) |
| RequestNextHeaders | 42 | empty nested payload |
| DoneHeaders | 43 | empty nested payload |
| RequestHeaders | 45 | lowHash (1), highHash (2) |
| RequestBlockLocator | 46 | highHash (1), limit (2, uint32) |

The nested Hash message is bytes field 1 containing exactly 32 bytes. For example a canonical one-hash locator starts `0a 22 0a 20`, followed by the 32 hash bytes. The public TN10 genesis fixture comes straight from archived [genesis.rs](../../consensus/core/src/config/genesis.rs):

`f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370`

## API and constraints

Namespace `kaspa.peersync`:

- `payload_field(SyncPayload)` exposes the exact oneof numeric tag. `encode_payload(SyncPayload)` returns the canonical nested protobuf body; `decode_payload(tag, bytes)` returns a typed payload or refusal. `HeadersRequest` and `LocatorRequest` hold the checked hashes and u32 limit. The codec omits zero limit when encoding, accepts explicit zero and scalar/hash field order variation for that request, and preserves repeated hashes. Addresses, transaction IDs and block hashes use different domain types elsewhere; this package handles only the named sync hash fields.
- `build_locator(chain, limit)` accepts an explicitly supplied selected-parent chain ordered from its pruning point to the requested high block. Each ChainEntry must have a unique 32-byte hash and strictly increasing blue score. This is a replay of the pinned [locator builder](../../consensus/src/processes/sync/mod.rs) and [lowest-chain-ancestor traversal](../../consensus/src/processes/traversal_manager.rs): start from high, choose lowest ancestor at or above target blue score, double the gap at each step, end at low or the nonzero limit. Gaps in scores can cause repeated hashes, just as the source algorithm can. With zero limit, source comparison against pushed length never matches 0; this supported lab lane instead walks to low under its fixed bounds. Arithmetic overflow is refused, not allowed to trap. **Caller-supplied chain/blue scores are not independently verified by this function.** It does not query a database, establish selected parent or pruning point, or build a real DAG.
- `begin_locator(request, nonzero_route_id)` and `receive_locator(session, response_id, request_id, payload, known_bodies)` are a deterministic one-response witness. Verify request/response ID correlation, the locator presence/first-high/count policy, then scan the supplied locator later-to-earlier in reverse to find the earliest listed hash known to have a local body. [v10 blockrelay flow](../../protocol/flows/src/v10/blockrelay/flow.rs) demonstrates the reverse body-presence scan; [request handler](../../protocol/flows/src/v10/request_block_locator.rs) sends response matching the request ID. The lab enforces extra first-high and nonzero limit count conditions and rejects any nonzero request ID in the response. Each session closes after one response or refusal. It reports Found/NoKnownBody/I/O-free error variants; no relay, retrieval or synchronization occurs. Caller-supplied body-presence facts are not a proof that those bodies exist.

Lab-specific bounds: at most 1,024 list hashes, only canonical nested Hash encoding, a 512-entry synthetic selected chain, exact input sizes and checked varint length. Unknown or duplicate scalar/required fields and nonminimal encodings are refused even if some would be accepted by generic protobuf. This is intentionally narrower than a generic decoder or upstream transport limits. No typed BlockHeaders (field 41) or actual header chunk traversal; these controls alone are not a header streaming implementation. The RequestHeaders low/high semantics still require actual consensus ancestry validation ([source](../../protocol/flows/src/v10/request_headers.rs)). No relay block retrieval/validation is implemented.

## Verification

```sh
blood check .
blood lint .
blood test . --engine vm
python3 verify_sync.py --blood /absolute/path/to/blood --protoc /absolute/path/to/protoc
# With a supported native compiler/linker environment:
python3 verify_sync.py --blood /absolute/path/to/blood --native
```
For larger runs use a writable workspace-scratch TMPDIR. The optional harness uses a disposable package and cache.

Executed on verified Blood 0.0.22 and libprotoc 3.13.0 with staged Clang 19:
- 14 checked-in VM tests, check OK and lint 0 findings.
- 33 independent protobuf vectors produced by protoc using pinned schema, including source-extracted public TN10 genesis hash, canonical scalar boundaries, two-hash request ordering, repeats and empty control bodies, and six schema-valid but domain-invalid missing/incorrect-sized hash payloads.
- 26 independent Python bisect-based locator cases: consecutive and sparse selected-chain scores, deterministic random selected-chain sequences and explicit/zero limits. Expected results are generated separately from Blood.
- **73/73 VM and 73/73 native** including checked-in and generated fixtures; check/lint zero findings.

Static tests also check all partial prefixes of both required header hashes, invalid hashes, overflow/nonminimal/duplicate scalar data, list count boundary, selected-chain shape, and correlated single-response state with earliest known-body selection. Fixtures are deterministic synthetic selected-chain data and public source hash values only. No transaction, socket, actual peer or outside network was contacted.

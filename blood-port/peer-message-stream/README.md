# Offline incremental Kaspa peer message stream

Native Blood implementation, with capability-free packages and a nested workspace. Bridges the bounded individual gRPC records and typed handshake/keepalive codecs already in the port into a complete **outer-envelope field inventory and one-event-at-a-time uncompressed message decoder**.

No sockets, open peer sessions, RPC, mining, signing, broadcast or external network use. Not an independent full Kaspa peer. The exact outer protobuf schema is supported only in the strict subset described below; nested application payloads remain opaque until their own semantic codecs are implemented.

## Pinned source

- Rusty Kaspa v2.3.0 [messages.proto](../../protocol/p2p/proto/messages.proto) declares the 49 oneof payload fields, u32 response route at field 101, and u32 request route at field 102. Reserved/gap numbers are not valid payloads. [p2p.proto](../../protocol/p2p/proto/p2p.proto) defines nested messages.
- [Message constructors](../../protocol/p2p/src/common.rs) define blank route IDs of zero, request and response IDs.
- [Router](../../protocol/p2p/src/core/router.rs) treats missing payload as an error, processes Reject as a terminal condition before choosing a route, and routes other messages by a nonzero response ID first, otherwise by payload type. Route hints in this lab use protobuf field numbers, **not** the Rust enum's in-memory ordinal. The hint is not a successful route subscription lookup.
- [Transport](../../protocol/p2p/src/core/connection_handler.rs) configures gzip and a 40 MiB decoded-message bound. This lab path uses the preceding uncompressed gRPC record codec; the Tonic 0.14.5 and gRPC header provenance is preserved in [grpc-record](../grpc-record/README.md).
- [Handshake](../peer-handshake/README.md) and [Ping/Pong](../p2p-codec/README.md) document the prior typed default-route fixtures and scope.

The workspace has local, exact byte-for-byte snapshots of implementation sources from these three preceding packages because Blood path dependencies must belong to a common-ancestor workspace. No outside package or network resolution is needed. `SNAPSHOTS.sha256` records each of the eight source/manifest files and the oracle checks hashes **and byte equality** against the original siblings. De-duplicate when the parent port introduces a unified workspace; do not silently modify the copied sources.

## Native API

Namespace `kaspa.peerstream`:

- `Envelope`: payload field number, request ID, response ID and the original nested bytes. `supported_payload` covers all 49 current declared oneof field numbers. `encode_envelope` emits a canonical order (payload followed by response/request IDs, default zeros omitted). `decode_envelope` accepts known fields in any order and explicit zero route scalars, validates lengths/limits/both u32 IDs before copying payload. It rejects missing/duplicate oneof, duplicate route fields, unknown/reserved tags, invalid wire types, nonminimal/overflowing varints and truncation.
- `frame_envelope` calls the original bounded gRPC record encoder. The configured envelope limit must not exceed 40 MiB and includes envelope overhead, not only the payload.
- `classify` calls the earlier typed codecs for Version/Verack/Ready and Ping/Pong, with blank routes required for those controls. It returns `Handshake` / `Keepalive` typed events, `RejectNotice` (opaque terminal notice) or `Routed` (opaque nested bytes with `ResponseId` or `PayloadField` route hint).
- `new_decoder(limit)`, `feed(mut decoder, chunk)`, `finish(mut decoder)` implement incremental processing. `NeedMore(consumed, required)` reports consumed bytes in the input slice and total record bytes required (including header). `Event(consumed, event)` returns one decoded event; caller retains the suffix beginning at the consumed count. `Fault(consumed, reason)` closes the decoder, frees its partial buffer and will not resynchronize after a malformed record. Reject events close it before consuming any following record in the same chunk. `finish` distinguishes a clean message boundary and a truncated buffered record, not gRPC status or peer success.

It retains at most one in-progress record; header-only declared size never reserves a body. On completing a record it validates and copies the payload, so transient memory includes buffered record and decoded payload. Smaller caller limits and processing one record per event bound work and avoid an unbounded output queue.

## Deliberate limits

- Generic protobuf permits representations beyond this strict bounded outer subset (e.g. duplicate fields, unknown fields, overlong varints); this lab rejects them. It does not recursively inspect all nested fields or reproduce upstream schema-aware prevalidation, message-specific size limits, semantic domain conversions or consensus checks.
- Typed controls inherit the stricter prior codec bounds and canonical forms, and reject nonblank route IDs for these controls. Reject notice is classified by tag, not by decoding/validating a reason string. No legitimate session authentication, peer flow authorization, version/network gating from a live connection, router subscriptions, timers, mutable peer state, flow-control budgets or transport scheduling. The separate prior offline handshake gate can be evaluated independently.
- No gzip/decompression (flag 1 is unsupported); nonzero invalid flags refuse. No HTTP/2, TLS, actual Tonic negotiation, metadata, trailers, socket layer or live interoperability. Full frame length and field selection are not enough to validate a block or transaction.

## Verification and replication

From this directory (workspace root):
```sh
blood check .
blood lint .
blood test . --engine vm
python3 verify_stream.py --blood /absolute/path/to/blood --protoc /absolute/path/to/protoc
# On supported host with staged native compiler/linker:
python3 verify_stream.py --blood /absolute/path/to/blood --native
```
Set TMPDIR to a suitable writable workspace scratch directory for larger builds. The oracle generates tests only in a temporary nested workspace, not in the source package.

Executed Blood 0.0.22, libprotoc 3.13.0, staged Clang 19:
- 15 checked-in VM tests, check OK, lint 0.
- Eight byte-identical copied implementation/package-manifest source snapshots verified against sibling packages and their recorded SHA256.
- 58 extra independent tests: protoc encodes **all 49 declared payload variants** from exact archived schemas, serializes eight populated nested messages (including actual-format Ping/Pong/Version), and cross-checks the complete field-number census. Python's independent struct serializer provides the exact uncompressed frame prefixes; all vectors compare envelope fields, payload and framed bytes.
- **73/73 VM and 73/73 native**, including the 15 static and 58 generated tests. Check/lint zero findings.

Static fixtures exercise routing with maximum u32 request ID, invalid/reserved fields, outer duplicates and lengths, strict control decoding, every split of an actual-format Ping record, coalesced records, exact consumption, truncation on end-of-input, compression/size failure, malformed-message poisoning and terminal reject. These are schema-derived synthetic public-format vectors, not captures from a live peer. No actual state was broadcast or changed.

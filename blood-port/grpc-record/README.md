# Offline uncompressed gRPC record codec

A capability-free Blood implementation of the five-byte gRPC message-record header and opaque uncompressed body. This is one building block below the Kaspa protobuf codec, not a gRPC transport or a P2P node.

## Exact provenance and scope

* The archived Rusty Kaspa 2.3.0 [Cargo.lock](../../Cargo.lock) pins `tonic` 0.14.5, checksum `fec7c61a0695dc1887c1b53952990f3ad2e3a31453e1f49f10e75424943a93ec`.
* The pinned Tonic [encode.rs](https://docs.rs/tonic/0.14.5/src/tonic/codec/encode.rs.html#181-205) constructs the same record header: an unsigned compression flag, followed by an unsigned 32-bit message length in network byte order. The [gRPC HTTP/2 specification](https://github.com/grpc/grpc/blob/master/doc/PROTOCOL-HTTP2.md) also defines this representation and makes clear that HTTP/2 DATA boundaries need not line up with message-record boundaries.
* Kaspa's pinned [P2P connection handler](../../protocol/p2p/src/core/connection_handler.rs) uses Tonic, negotiates gzip, and configures a 40 MiB receive limit. The new package never accepts larger uncompressed records, and it can enforce a smaller caller bound. **Gzip is deliberately unsupported**, which means this is not full Kaspa peer interoperability.
* The independent keepalive body fixtures use [messages.proto](../../protocol/p2p/proto/messages.proto) and [p2p.proto](../../protocol/p2p/proto/p2p.proto) from that checkout. The encoder accepts opaque bytes, however; it does not assert those bytes are a valid Kaspa message.

Example: Ping with nonce 150, serialized by protoc, is `82 01 03 08 96 01`. Our uncompressed record prepends `00 00 00 00 06`, yielding `00 00 00 00 06 82 01 03 08 96 01`.

## API

The `kaspa.grpc_record` namespace exposes:

* `frame_message(payload: [u8], limit: u64)` returns the complete uncompressed record or `.None` if the body exceeds the caller's limit or the limit itself exceeds 40 MiB.
* `inspect_record(data: [u8], offset: u64, limit: u64)` is allocation-free. It reports `.Complete(n)` with the exact number of bytes consumed, including the header; `.NeedMore(n)` with the total bytes required relative to the offset; `.TooLarge(n)` with the declared body length; or `.UnsupportedCompression`, `.InvalidFlag`, `.InvalidOffset`, `.InvalidLimit`. The caller retains incomplete data and supplies the next bytes; for complete coalesced records, advance the offset by the reported consumed count. It does not copy or allocate a buffer from the declared size.
* `deframe_exact(record: [u8], limit: u64)` returns the body only after a complete record validates. Trailing bytes are refused. Use the inspector to distinguish the rejection reasons or to process multiple records. Empty message body is legal at the gRPC record layer; empty input is not a complete record.

Record-length arithmetic is performed in u64, the maximum declared length fits u32, the narrower caller limit is checked before a complete body is acknowledged, and the 5-byte header is read only after checking that it is present. This is an offline codec; it does not implement buffering from a socket, decompression, HTTP/2 flow control, gRPC metadata, timeouts, status/trailers, transport security, full protobuf decoding, application validity or live peer communication.

## Verification

Blood 0.0.22:
```sh
blood check .
blood lint .
blood test . --engine vm
python3 verify_records.py --blood /absolute/path/to/blood --protoc /absolute/path/to/protoc
# With supported native Clang and linker available:
python3 verify_records.py --blood /absolute/path/to/blood --native
```

Ten checked-in tests cover small and empty messages, actual Ping/Pong bytes, byte-order boundaries, all prefix truncation boundaries for a sample record, coalesced records and partial tail, caller limits, flag rejection, offsets and the 40 MiB inclusive ceiling without allocating giant buffers. The optional harness uses Python's independent unsigned big-endian struct serializer for canonical records and protoc applied directly to Kaspa's original schemas for the two message types. It generates 38 additional cases, including large declared lengths tested by header inspection alone. It uses a temporary package and build cache.

Executed results:
* static suite: 10/10 uncached VM tests, check OK and lint 0 findings.
* independent oracle suite: 48/48 VM and 48/48 native tests (10 static + 38 generated); check OK and lint 0 findings. Compiler Blood 0.0.22, libprotoc 3.13.0 and staged Clang 19.

These tests establish record-level framing compatibility for uncompressed data and the documented bounds; no peer, RPC service, transaction or network operation was performed.

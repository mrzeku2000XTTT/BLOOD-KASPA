# Offline P2P keepalive codec

This Blood package encodes and decodes one **default-routed Ping or Pong protobuf message** for the v10 peer protocol in this Rusty Kaspa v2.3.0 checkout. It has no capabilities and makes no network calls.

For example, a Ping with nonce 150 is `82 01 03 08 96 01` (hex); the matching Pong is `8a 01 03 08 96 01`. A Ping with nonce zero is `82 01 00`: the enclosing Ping is present, but proto3 omits the zero-valued scalar. All 64 bits of the nonce are preserved.

**Source of truth in the archived node:**

* [messages.proto](../../protocol/p2p/proto/messages.proto): KaspadMessage oneof fields 16 (Ping) and 17 (Pong); optional-on-the-wire route values are fields 101 and 102.
* [p2p.proto](../../protocol/p2p/proto/p2p.proto): both payloads have uint64 nonce in field 1.
* [v10 ping flow](../../protocol/flows/src/v10/ping.rs), [message constructor](../../protocol/p2p/src/common.rs), and [blank route ID](../../protocol/p2p/src/core/router.rs): both messages use zero route IDs; the response echoes the received nonce.

**Interface.** `encode_keepalive(Keepalive { pong: false, nonce: 150 })` returns bytes. `decode_keepalive(bytes)` returns an optional Keepalive; false = Ping, true = Pong. The accepted default protobuf serialization occupies 3–14 bytes.

**Boundaries.** The decoder deliberately accepts only bytes in the representation the encoder emits. Other valid protobuf representations with unknown fields, duplicate fields, explicit default values or route fields are outside this package's scope. It does not wrap gRPC records or implement HTTP/2, handshake, discovery, timers, general message dispatch, peer sessions, or an independent node. No peer or RPC service was contacted.

**Reproduce (offline):** Use Blood 0.0.22 and a proto3-capable `protoc`. With this folder as the current directory:
```sh
blood check .
blood lint .
blood test . --engine vm
python3 verify_protobuf.py --blood /absolute/path/to/blood --protoc /absolute/path/to/protoc
```

The eight checked-in tests cover known bytes, zero/default omission, multibyte encodings, uint64 limits, truncated or incorrectly sized envelopes, wrong field tags, unsupported extra fields and integer bounds. The optional Python harness invokes protoc on both **original schema files** (messages.proto imports p2p.proto), then checks Blood encoding and decoding against 86 independent fixtures: both message types, all varint widths, and fixed-seed samples. It only uses the Python standard library and temporary files. On Blood 0.0.22 and libprotoc 3.13.0, check passed, lint reported zero findings, and the VM ran 94/94 (8 checked-in + 86 generated). This is schema-level interoperability evidence, not a Rust-node integration or network trial.

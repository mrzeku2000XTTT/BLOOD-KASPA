# Offline TN10 peer handshake codec and negotiation

Pure Blood, no capabilities. Encodes and decodes one bounded `Version`, `Verack` or `Ready` default-routed protobuf envelope, validates a synthetic peer identity/network/version decision, and evaluates a normal two-direction handshake transcript. No sockets, no actual peer, no live node or complete handshake/consensus interoperability claim.

## Source of truth (archived Rusty Kaspa 2.3.0)

- [P2P envelope](../../protocol/p2p/proto/messages.proto) and [payloads](../../protocol/p2p/proto/p2p.proto) define Verack (field 19), Version (20), Ready (50). The actual [handshake](../../protocol/p2p/src/handshake.rs) uses blank-route messages, and concurrently exchanges Version and Verack before the separate Ready exchange.
- [Version conversion](../../protocol/p2p/src/convert/messages.rs) and [Version model](../../protocol/p2p/src/convert/model/version.rs): 16-byte PeerId (UUID), 256-byte user-agent policy, optional address, services and timestamp, optional subnetwork and relay flag. Timestamp is proto3 int64; we preserve its two's-complement raw u64 bits, including negative values, matching Rust's wire cast.
- [NetAddress conversion](../../protocol/p2p/src/convert/net_address.rs) uses 4-byte IPv4 or 16-byte IPv6 and a port that must fit u16. Upstream sends address timestamp zero and ignores that field on receipt; our wire model preserves its bits.
- [PeerKey](../../protocol/p2p/src/core/peer.rs), [PeerId](../../utils/src/networking.rs), [flow context](../../protocol/flows/src/flow_context.rs): duplicates match identity **plus canonical transport IP**, self identity is refused, network names must match, advertised version 10 applies v10, advertised >=11 applies v11, older versions are refused.
- [Network ID](../../consensus/core/src/network.rs) and [network name](../../consensus/core/src/config/params.rs) derive the exact P2P string `kaspa-testnet-10` (not the human-facing `testnet-10`). [SubnetworkId](../../consensus/core/src/subnets.rs) uses 20 bytes.

## Interface

- `encode_version(VersionInfo)`: canonical normal protobuf field ordering with default-valued scalars omitted. `encode_verack()` and `encode_ready()` return the empty message payload envelopes `9a 01 00` and `92 03 00`.
- `decode_message(bytes)`: returns an optional typed handshake message. Version contains protocol version, services, raw int64 timestamp bits, optional address, ID bytes, UTF-8 user-agent bytes, relay flag, optional subnet and UTF-8 network bytes.
- `gate(version, local_id, connection_ip, existing_peer_keys)`: deterministic TN10-only policy decision. Use already validated, canonical supplied transport IPv4/IPv6 bytes, not the advertised address. The caller supplies the identity roster; one accepted protocol result does not prove authentication or peer liveness.
- `evaluate_transcript(events, local_id, connection_ip, existing_peer_keys)`: offline normal-exchange model. Local Version send and peer Version receive are independent; each Verack depends on the corresponding Version action. Gate the actual peer Version once both Version/Verack paths are complete. Both local and remote Ready actions must occur before Complete. Includes crossed ACK paths and either ordering of Ready. Missing, duplicate and early actions do not complete.

## Deliberate scope limits

Bounded lab decoder: at most 512 output/input bytes per envelope, 256 bytes for user agent and 64 for network, 4/16 for address, 16 for peer ID and 20 for optional subnet. Reject malformed UTF-8, invalid widths, overflow, bad lengths and trailing bytes. Reject unknown or duplicate known fields, nonminimal varints and explicit route metadata; it can parse ordinary reordered known Version fields but is not a general protobuf implementation. Upstream truncates an oversized user agent while preserving characters, whereas this strict lab subset rejects it. Our optional subnet wire codec preserves presence; the TN10 lab gate deliberately rejects any present subnet, a stricter subset than Rust's receive path. Identity list length is bounded to 4,096.

No ban-list or configurable user-agent rules, no remote-address normalization, no peer authorization, no entropy, no clock/timeouts, no real router queues, no address manager, no network, no gRPC compression/headers, no block synchronization. The transcript evaluates ordered logical events; it intentionally rejects early Ready rather than emulate Rust's early-subscription queue behavior. It does not schedule concurrent I/O or prove full stateful behavior. The encoder is generic enough to represent other network strings for offline negative fixtures; the only permitted policy acceptance is exact TN10.

## Independent verification

```sh
blood check .
blood lint .
blood test . --engine vm
python3 verify_handshake.py --blood /absolute/path/to/blood --protoc /absolute/path/to/protoc
# With the verified supported native Clang/linker environment:
python3 verify_handshake.py --blood /absolute/path/to/blood --native
```

18 checked-in cases exercise:
- Known canonical Version/Verack/Ready fixtures and round-trip all represented fields.
- Negative signed timestamp bit patterns, uint64 service limits, IPv4/IPv6, Unicode/size bounds, optional subnet presence and incorrect lengths.
- All truncation prefixes of one full message, malformed tags, repeated/unknown fields, overflow and unsupported routes.
- v10/v11 negotiation (including 0, 9, 10, 11, 12 and uint32 max), network suffix/prefix, self/duplicate identity, address vs transport IP distinction and a restricted subnet policy.
- Logical direction-independent exchange through Ready with normal and rejected transcripts.

The optional standard-library Python harness uses protoc directly on the archived original schema. It generates 34 independently serialized fixtures, including 23 valid Version variants (checks complete decoded fields and exact encoded bytes), eight schema-valid but locally refused fields/values, both controls and a nonzero route rejection. It uses a temporary Blood package and isolated cache.

Executed on verified Blood 0.0.22, libprotoc 3.13.0 and staged Clang 19:
- Checked-in: 18/18 uncached Blood VM; check OK and lint zero findings.
- Oracle with checked-in suite: **52/52 VM and 52/52 native**; check OK and lint zero findings.

The result establishes a bounded offline wire/policy and logical transcript witness. It is not a connection to Testnet 10 or a working independent Kaspa peer.

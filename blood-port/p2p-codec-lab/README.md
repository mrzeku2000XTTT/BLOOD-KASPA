# Kaspa advertised peer addresses (offline Blood codec)

This is the typed body for `KaspadMessage.addresses` (oneof **1**), not a second implementation of the envelope or handshake. At BLOOD-KASPA commit `dd615a2ad02a18df5f1171c8efcde23c9b98b7b1`, the existing peer-message-stream classifies this as a routed opaque payload, and the reference loopback client deliberately replies with an empty address list. The new decoder and encoder can consume/produce the nested bytes. This does not change that client, start a node, add an address manager, dial a peer or publish addresses.

**Behaviour**: Decode repeated protobuf NetAddress messages into an ordered list of raw network-order IPv4 (4 bytes) or IPv6 (16 bytes) and checked u16 port. Preserve repeated addresses and accept port 0 as the reference conversion does. Accept a canonical int64 timestamp (including negative) but omit it on re-encoding: upstream explicitly ignores the legacy timestamp. Encode in protobuf field order with proto3 scalar defaults omitted. The inbound limit is 2,500 entries and outbound limit 1,000 at the peer flow boundary, not limits of protobuf itself. The caller must supply the outbound subset; we do not sample or filter routes. Empty input is a valid empty AddressesMessage, and one invalid address rejects the entire input.

**Intentional limitations**: Known fields only, no duplicate scalar/byte fields, normal varints, single-byte inner lengths and a maximum bounded input of 87,500 bytes. Some otherwise valid protobuf encodings are thus outside this profile. IPv4 and IPv6 are preserved as octets, including all-zero values: this codec is not a public-address validator or a policy that trusts or connects to a received address. No key, seed, signing, I/O or networking access is granted. This is not a peer handshake, address manager, P2P node, or live connectivity proof.

## Reproduce

Use Blood v0.0.22, a local protoc, pinned local Rusty Kaspa source, and a local BLOOD-KASPA checkout for the optional composed test. Absolute paths are accepted. No downloads are performed. The verifier checks SHA-256 of the schemas/conversion/flow sources before running; tests and caches use isolated temporary directories. Add `--native` when a working Clang/linker are configured for Blood.

```sh
python3 verify_addresses.py --rusty-kaspa /path/to/rusty-kaspa --blood /path/to/blood --native
python3 integration/verify_stream.py --rusty-kaspa /path/to/rusty-kaspa --blood-repo /path/to/BLOOD-KASPA --blood /path/to/blood --native
```

The first verifier creates 40 cases from the actual pinned protobuf schemas with libprotoc, including two literal Rust upstream test IPs, port and timestamp boundaries, order/duplicates, malformed frames and legal generic protobuf data outside the typed domain. Three more checked-in Blood cases cover 1,000/1,001 sent, 2,500/2,501 received, and refusal to encode an invalid IP width. This establishes byte and semantics parity on those vectors, not blanket equivalence on all protobuf inputs. It does not compile a full Kaspa node or claim a live testnet exchange.

The optional second verifier uses the user's actual existing peer-message-stream source. It frames an actual protoc-generated KaspadMessage with an advertised address and response ID 42, feeds the uncompressed record in two fragments through `kaspa.peerstream.feed`, checks the emitted route and field, and verifies typed decode and re-encode of the payload. It only stages source under a private temporary workspace; it does not modify the existing stream or dial an address.

Pinned upstream source: Kaspa [v2.3.0, commit 2607c462](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04). Wire fields: `protocol/p2p/proto/{p2p,messages}.proto`; reference IPv4/IPv6 conversions and port range: `protocol/p2p/src/convert/net_address.rs`; atomic list conversion: `protocol/p2p/src/convert/messages.rs`; flow limits: `protocol/flows/src/v10/address.rs`.

# Native Blood peer-discovery receive session (offline integration)

This moves the merged advertised-address codec into a bounded **one-request lifecycle**, rather than just decoding a record in isolation. The session returns a list of advertised candidate endpoints, **not** connected or authenticated peers. No route, address database, daemon, or socket is changed.

## Data path

1. The host supplies a nonzero per-connection handle, its canonical transport IP, and the expected fixture peer identity/IP. `open` rejects a nonmatching peer and runs the existing `kaspa.peerhandshake.evaluate_transcript` TN10 handshake checker. Only a completed, accepted exchange can allocate the discovery decoder. These are local flow-admission guards; the version ID is *self-reported*, not proof of identity. The helper cannot authenticate a compromised caller.
2. `request` emits one real gRPC-framed, empty/default `RequestAddresses` (field 6), through the existing Blood envelope and gRPC codecs. Each session permits exactly one. The caller owns sending; this fixture never sends.
3. `receive` uses `kaspa.peerstream.feed` for partial/coalesced records, checks the default payload route (field 1, zero IDs), and calls `kaspa.address_wire.decode_addresses`. A valid list is returned whole, ordered, once. A bad second entry does not expose the first. Wrong-owner calls consume no bytes; unrelated routed or keepalive events are returned to the caller with their precise consumption count. Malformed frames and peer reject notices end the flow. `disconnect` discards incomplete state; reconnecting needs a new handle and handshake.
4. The host must limit this decoder to the discovery fixture: its 87,532-byte envelope cap is intentionally **not** a general P2P block-stream limit. There is no timeout clock, dialing, address-manager insertion, discovery scheduler, public peer, cryptographic signing, or authority over blocks or wallets. Production multiplexing must hand off complete events from a shared router rather than feed arbitrary large blocks into this small decoder.

## Upstream reference

[Rusty Kaspa v2.3.0 ReceiveAddressesFlow and SendAddressesFlow](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/v10/address.rs) send via `make_message!`, and [flow registration](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/v10/mod.rs) subscribes to `Addresses`. Receiving **does not require a nonzero correlation ID** here. Non-default response IDs belong to other routed consumers. Refusal of a nonzero request ID on a default-route Addresses packet is this fixture's strict input profile, not an assertion that Rust rejects every such packet. The existing codec caps received lists at 2,500 and outgoing lists at 1,000. The verifier pins the upstream schema and flow files by digest and generates wire vectors with local protoc; it does not execute a Rust peer.

## Reproduce

With BLOOD-KASPA checked out, local Blood 0.0.22, local protoc and a native toolchain available:

```sh
python3 blood-port/next-peer-integration/verify.py --upstream /path/to/pinned/rusty-kaspa --native
```

Actual observed result on merged base `643b5dde`, local libprotoc 3.13.0: **Blood check passed; 12/12 VM and 12/12 native**. Eight independent protoc frames were generated, including an exact 7-byte request and a 40-byte two-address response. All 40 possible first-fragment lengths below the complete response were exercised in both engines. IPv4/IPv6 order/ports, mixed routes, wrong network/peer/owner, duplicated request, malformed batch, over-cap record, EOF mid-frame, and peer reject are covered. Staging copies the existing stream and codec to a disposable workspace without modifying either.

The module is native Blood code, not a Rust wrapper. It is not installed in the running node and is not a claim of public TN10 discovery, trust, or sync. The next integration point is the post-handshake peer dispatcher: route its default Addresses event to the outstanding owner, and pass accepted candidates into a separately tested bounded address policy.

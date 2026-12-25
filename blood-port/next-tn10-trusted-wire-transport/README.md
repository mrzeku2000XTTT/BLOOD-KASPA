# Native TN10 post-proof trusted-data transport diagnostic

This connects the exact earlier Blood h2c/HTTP2 streaming client (pinned official
v11 Version/Verack/Ready/Ping, literal loopback only) with the bounded raw trusted
capture from `next-tn10-trusted-inbound-framing`. It is a diagnostic of
**actual same-session protocol sequencing**, **not a real current pruning
proof**, independent consensus authority or a synchronized node. The parity
register remains open for both `kaspa-p2p-lib` and `kaspa-p2p-flows`.
Pinned official reference is v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`; TN10 only.

## Reference-only source

`trusted_reference.blood` exports only
`retrieve_reference_genesis_trusted_diagnostic(port,max_ms)` and immutable
receipt getters. It owns one literal `127.0.0.1` channel and one bidirectional
gRPC call; no arbitrary URL, public address, DNS discovery, transaction,
wallet, keys, state writes or relay. The call timeout covers both operations
and is no more than 20 seconds, with 2s connect, 2 MiB individual envelope
and 16 MiB / 512 message queue bounds. Proof cap is 1 MiB and 512 messages,
trusted receiver cap is independently 2 MiB and 128 rows / entries with
exact directional record caps. The source reuses the existing authenticated
*protocol-shape* handshake, not cryptographic peer authentication, and
`begin_budgeted/receive_budgeted` proof decoder. No public transport path is
changed. No actual IBD eligibility arises from a complete wire proof.

1. Check official-agent, exact TN10 v11 Version, Verack/Ready/Pong.
2. Send field 48 (request ID 71) on that same stream; complete all 251
   exact singleton genesis proof levels with canonical configured TN10
   genesis witness matching the independently pinned genesis header.
   Invalid/incomplete/wrong-route or incomplete levels stop before field40.
3. **Only in this explicit configured-genesis diagnostic**, send field40
   (request ID 73) on the same call. Normal pinned Rust IBD deliberately
   refuses equal local and proof pruning points *before* field40: this
   isolated diagnostic probes the actual reference peer's refusal, not a
   claim that a genesis proof is eligible for ordinary IBD.
4. Actual reference returns field47 with response ID 73 and exact configured
   genesis header, then a blank-route Reject22 with the pinned reference
   text "local pruning point is genesis …". This must be explicitly refused
   by the raw capture receiver. Require its exact canonical history and
   exact independently reconstructed refusal before producing the
   `TrustedGenesisRefusal` receipt. This is not a complete trusted-data
   Observation and may not be used to import anything.
5. Always cancel/release the call and close the socket.

`trusted_genesis_proof`, `trusted_genesis_history` and
`trusted_genesis_refusal` expose the exact structural proof review and raw
history/reject bytes for independent audit. No external authority bool or
ProofPin is manufactured. No state or current authority is granted. The
separate durable runtime's sealed generation/review checks remain its own
responsibility.

## Synthetic test-only transport

The fixture source is deliberately physically separate:
`fixture_client.blood`, `fixture_server.blood`, `fixture_vectors.blood`,
`entry.blood`. Never link these or their data into the unified production
runtime. The server identifies as `/BloodTrustedReplayFixture:0.0.22/`,
never official Rust. Synthetic fixed candidate header with no proven
consensus-valid 251-level proof is used **only** to exercise positive
transport framing after a structurally complete mock proof. The exact
independently protobuf-generated fixture stream has two history rows, three
metadata rows, one full expected-point body and 99 header-only rows. It
sends 99 entries, waits for exact blank field56, then sends remaining
entry + field37. The raw capture validates the body Merkle, routes, order,
and caps. The local fixture does not establish current or trust.

A fixture-server-only staged queue constant is increased from 64 to 256
as in the prior proof test harness to emit the large one-callback proof.
This change does not touch the production server or the client code.
The fixture can also emit an actual 2 MiB + 1 byte invalid gRPC body for
resource testing. Other negative modes cover incomplete/wrong proof
(no trusted request allowed), mismatched route/point, empty early Done,
connection closure, metadata duplicate and out-of-order capture, malformed
Merkle, timeout and one credit with no response. It does not claim to detect
a peer sending ahead when data is already buffered: it enforces local
receive/send sequence and the cooperative fixture logs exact request counters.
Closing the request after field37 is logical response completion, not a
claim that the persistent underlying P2P transport reached EOF.

## Reproduction

Use exact previously verified hydrated v2.3.0 sources and Blood 0.0.22, with
native compiler paths. `fixture_vectors.py` regenerates the independent
pinned-protoc synthetic proof and earlier hash-pinned structural vectors.
`stage.py` imports the prior exact source stage and verifies both previous
manifest ledgers. It excludes the external authority/session helper and
prior proof fixture CLI; copies only the pure prior wire decoder and new
raw capture. The fixture-only staging preserves the verified original
reference helper code. `STAGED-SHA256.txt` pins each exact staged file.

`verify_reference.py` launches the checksum-pinned official native binary
in a fresh OS user/network/PID namespace with only loopback (no external
route, --outpeers=0, --nodnsseed, --disable-upnp, --nogrpc, disposable local
configured genesis DB), checks actual proof and trusted-data refusal
daemon logs, independently compares both inbound raw messages to previous
captured exact bytes, and verifies no client durable files. No network
downloads or public requests. `verify_fixture.py` separately exercises
actual native clients and servers in isolated namespaces with source labels,
exact request counters and no client durable files.

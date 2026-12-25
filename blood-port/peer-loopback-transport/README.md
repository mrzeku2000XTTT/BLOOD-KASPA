# Native Blood local-loopback record carrier

First actual **native Linux TCP transport proof** for the bounded previous Kaspa handshake/message codec. Two independent Blood-managed OS sockets connect inside one diagnostic process. They use a server bound exclusively to `std.sys.SocketAddr.localhost(0)` (127.0.0.1, OS-assigned ephemeral port), query that port, then connect to the same loopback address. The functions never accept a connection destination/host/IP from data. No DNS, external addresses, real peers, live Testnet/Mainnet, or transactions/keys/funds. The listener exists only for each test with backlog one and reuse disabled. Sockets close through structured scope cleanup; each record has a 512-byte maximum message, a single monotone two-second receive deadline, and an external test timeout.

**Raw TCP carrying identity-compressed gRPC record bytes, not HTTP/2 or a working gRPC MessageStream.** The handshake is genuine over OS TCP local sockets but both sides are this Blood program. It does not establish independent Rusty Kaspa node interoperability, actual Kaspa transport compatibility, production security, or sync/admission.

## Native runtime and pinned wire

- Blood 0.0.22 released `std.sys.Net.Live` TCP listen/connect/accept/send/receive/close, `std.sys.Poll.Live` readiness and `std.sys.Clock.Live` monotone time, as verified through the release `share/skill/std.sig`. Package capabilities are Net and Clock; all 11 copied transitive codec files remain capability-free and byte-identical to peer-message-stream.
- [Kaspa P2P schema](../../protocol/p2p/proto/messages.proto) and [p2p.proto](../../protocol/p2p/proto/p2p.proto), [connection handler](../../protocol/p2p/src/core/connection_handler.rs): actual upstream service is HTTP/2 gRPC bidirectional `protowire.P2P/MessageStream`. This isolated harness deliberately bypasses HTTP/2. It sends *only* the previously verified 5-byte record envelope plus protobuf KaspadMessage.
- Both sides exchange Version (two distinct deterministic synthetic 16-byte identities, TN10 network, v11, disable relay), Verack, gate their received version, Ready, and Ping/Pong echo both directions (150 and max-u64 nonce). Policy uses actual 127.0.0.1 transport binding, not an advertised peer address. Wrong-network trace stops before Ready.
- Send splits each record into two actual socket calls. Receive reads into the previous incremental decoder one byte at a time; it does not assume TCP packet boundaries. Partial record plus half-close is detected as truncation, compressed flag rejected, a silent connected socket times out. No unbounded receive or background daemon.

## Known official gRPC availability blocker

Pinned Blood release has a **documented** first-party package ([Blood v0.0.22 grpc README](https://github.com/anomalyco/blood/blob/v0.0.22/pkg/grpc/README.md)) and packaged `pkg.sig` describes Channel.bidi_stream, ServerConnection, HTTP/2 and streaming. That is interface metadata; the source package was not shipped in the verified Linux release. A clean isolated package manifest with `Dep { name: "grpc", source: .Blood }` could not resolve in strictly offline mode. Exact command and output in `GRPC-OFFLINE-PROBE.md`. No fetching unverified dependencies, sockets outside the loopback test, or claimed HTTP/2. Next gate is pin and independently inspect official package sources/dependency closure, then prove actual h2c `/protowire.P2P/MessageStream` before any independent node.

## Reproduce and evidence

From the workspace root, with verified Blood 0.0.22:
```sh
blood check .
blood lint .
# Pure source-contained byte oracle, no socket:
blood test . --engine vm -k "protoc wire"
# Explicitly executes local-only ephemeral TCP, needs native compiler:
blood test . --engine native --timeout 10
# Independent fixture and exact source-equivalence revalidation:
python3 verify_loopback.py --blood /absolute/path/to/blood --protoc /absolute/path/to/protoc
# add --native to run local-only socket tests (staged Clang 19 on Linux for recorded run)
```
Use TMPDIR in writable workspace scratch. Script uses an isolated DB/workspace and 45-second timeout. Source-contained fixture oracle uses libprotoc 3.13.0 from original `messages.proto` and Python struct big-endian framing to compare two Version, Verack, Ready, two Ping and two Pong byte records.

Verified: **5/5 uncached native tests** (four actual local TCP checks, one pure eight-vector oracle); **1/1 uncached VM pure oracle**. Running all four actual host socket tests on VM was explicitly refused by Blood ("host effects require native execution"); this is a VM limitation, not four passed actual-socket tests. An earlier three-byte native socket probe also passed before the full exchange. `check` OK, lint zero. Only local sockets were used. Prior peer-message-stream files were not edited. The tests do not publish or connect to external nodes.

# Two independently launched native Blood h2c processes

Separately starts a native Blood **server process** and a native Blood **client process** through real OS process launch. Each uses the actual pinned official Blood HTTP/2/gRPC runtime from `../peer-grpc-transport`; the previous test used two sockets/tasks within one native process. This witness proves process independence, real local h2c `/protowire.P2P/MessageStream`, bounded readiness/accept/stream termination, and deterministic transport outcomes.

**Same Blood implementation on both sides, not independent Rusty Kaspa/Go node interoperability.** No external hosts, real peers, live TN10/Mainnet, RPC, transactions, actual chain, custody, signing, funds, or publication.

## Source and isolation

- `verify_independent.py` first invokes the earlier source verification routine: 158 pinned official Blood v0.0.22 Git object identities (MIT source, exact originals and 7 deterministic test-only manifest adapters), and 6 exact prior Kaspa codec snapshots. It rechecks the previous transcript source SHA256 in `TRANSCRIPT-SHA256.txt`, copies the verified runtime and the exact original `transport_tests.blood` unchanged to a disposable local build workspace, adds this package's independent process entrypoint and builds the native binary offline. Prior packages remain untouched. No duplicated vendor runtime, new imports, fetches, unverified scripts, or binary installer. Both native endpoints use unchanged earlier verified official Channel/ServerConnection and exact public Kaspa fixture logic.
- The single executable runs in explicit `server` or `client <local-port> <mode>` role. Server chooses `std.sys.SocketAddr.localhost(0)`, backlog one/address reuse disabled, checks OS-assigned port then prints `READY 127.0.0.1 PORT PID PID`. It waits at most 4 seconds using real Poll readiness, nonblocking accept, one official h2c stream and up to 8 seconds connection polling; clean close returns 0, idle accept timeout returns 2. Client accepts numeric local port only (1024–65535), never a hostname or URL; prior client internally fixes literal IPv4 loopback, opt-in h2c and 2s connect/4s call deadlines. Input bytes and queue limits are the earlier 512-byte message/8 messages/4096-byte queue bounds.
- Harness parses exact readiness line (5s deadline), validates the printed PID against the actual subprocess PID and the port bound to 127.0.0.1, then launches the client separately. No arbitrary network address supplied. It checks exact client marker (including independent PID and expected mode), server closed marker, empty diagnostic stderr, and exit status. Per-process waits bounded, kill/wait cleanup on failures; one idle test never launches a client. No enduring daemon. A malformed destination is refused without opening a socket.
- Proof inherits pinned [Kaspa messages.proto](../../protocol/p2p/proto/messages.proto), [p2p.proto](../../protocol/p2p/proto/p2p.proto), [Blood source and evidence](../peer-grpc-transport/README.md). Original message transcript performs synthetic TN10 Version, Verack, Ready, Ping/Pong (150 and max-u64 in opposite directions), real HTTP/2 half-close/grpc-status OK; wrong-network fails with InvalidArgument, oversize send refuses ResourceExhausted, wrong path Unimplemented. Client success marker only emitted after prior typed transcript verifies expected result. Server close alone is not protocol acceptance.

## Reproduce

From this package directory with pinned Blood 0.0.22:
```sh
# Source parity, check, lint and one pure VM CLI test only:
python3 verify_independent.py --blood /absolute/path/to/blood
# Explicit local-only process launch and compact evidence:
python3 verify_independent.py --blood /absolute/path/to/blood --native --receipt VERIFICATION.json
```
Configure native Clang as appropriate and set TMPDIR to writable workspace scratch. The script builds a disposable executable; no binary is shipped here. Recorded compiler: blood 0.0.22 (#22a8a91f, store vintage #97d9c993), staged Clang 19 Linux x86-64.

## Recorded result

**check OK, lint 0, pure VM 1/1**, standalone native executable built (1977200 bytes, SHA256 in receipt). **5/5 process scenarios passed**, plus malformed destination refused rc3. Four separately launched actual server/client PID pairs for valid, wrong-network, oversized and wrong-path each reached readiness on local ephemeral port, verified expected code/transcript and exited rc0 after shutdown; fifth server had no client and exited rc2 after bounded accept deadline. Exact process IDs, ephemeral ports, return codes and executable digest are in VERIFICATION.json; future runs use different assigned port/PIDs. The runtime proof is native process execution and not VM.

## Independent implementation blocker

No executable `kaspad` / `rusty-kaspad` / `kaspad.exe` exists in PATH or the available authorized workspace inventory; no `rustc` or `cargo` in PATH or standard inspected executable locations. The supplied pinned Rust source tree is present but no built trusted independent fixture server was found. No actual Rust node was built/launched and no real chain or external network was touched. Next acceptance gate remains a separately verified Rusty Kaspa or other independently implemented local fixture peer, with network egress isolated before testing. These results do **not** claim mixed implementation interoperability.

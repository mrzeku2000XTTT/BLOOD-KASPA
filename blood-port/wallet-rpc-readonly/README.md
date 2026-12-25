# Native Blood watch-only local RPC observer

Standalone pure Blood client against the actual previously verified
tn10-native-loopback-node native h2c gRPC service. Loopback-only and
bounded to the pinned laboratory, **not a general Kaspa wallet RPC client**.
No private keys, signing, transaction construction/submission, network
discovery, balance/UTXO subscription, custody, authenticated current state,
or real wallet funds.

The native client accepts only a numeric port 1024–65535 pointing at
literal 127.0.0.1; no endpoint input, arbitrary payload, DNS, credentials,
TLS claims, public network or write method selection. It uses exact
official pinned Blood RPC and HTTP/2 packages, fixed MessageStream path,
finite connect/call timeouts, identity request/response framing, queue
caps and eight predefined, empty read-only requests. A caller's valid
testnet watch address is checked locally and never put in a request. The
client validates exact reply identities and response kind, minimal
bounded protobuf, known fields/wire types, required shape, no duplicate
scalar, no typed RPC errors. Peer information is counted without
exposing peer identity/address/times. Independent pinned request and
reply vectors and malformed controls exercise the protocol.

Read-only methods: GetCurrentNetwork (1001), GetInfo (1063), GetServerInfo
(1092), GetSyncStatus (1094), GetBlockCount (1033), GetSink (1012),
GetBlockDagInfo (1035), GetConnectedPeerInfo (1016). Exact known Blood
0.10 genesis-only server version, Testnet-10 network, configured genesis
sink, reported API 0/0, no UTXO index, no synced state, no mempool, DAA0,
and consistent block/header estimates are required. These RPC estimates
are reported as 0, not the one authenticated local genesis record count
tracked in the separate sealed startup CLI. Sync/UTXO-index claims,
wrong route/ID, inconsistent counts/DAG sink/DAA or malformed payload
refuse instead of producing balance or current authority. Difficulty
fixed64 and runtime peer timestamps are bounded/read/skipped rather
than interpreted as accepted-chain claims. The maximum peer roster is
one because this is the integrated native bounded fixture server.

    blood-wallet-rpc-watch status <local-rpc-port>
    blood-wallet-rpc-watch balance <local-rpc-port> <public-testnet-address>

The status is a read-only **observation**, not a cryptographic peer
authority; local h2c is explicitly reported unauthenticated. Even if
all eight response fields match, it returns balance:null and
UnavailableUnsynced with currentStateAuthority:false. A wallet balance
request uses exactly the same eight empty status reads, returns explicit
exit3 with the locally validated watch address and null balance. Failed
transport/protocol/argument returns exit2, no fabricated result.
This complements the separate sealed filesystem wallet-readonly-cli;
it deliberately does not grant current UTXO authority from a loopback
response nor confuse verified historical fixture balances with live
network state.

## Test in isolated local namespace only

Fresh source-only clone prerequisite:
    python3 blood-port/cli-replay/fetch_public_corpus.py
Use pinned native Blood 0.0.22 and LLVM/Clang19, disk-backed TMPDIR.
The dedicated runner verifies the inherited integrated node and official
runtime source pins, stages both native programs in isolated independent
workspaces, builds a genuine current integrated native loopback node and a
separate wallet RPC client. It uses the existing tested unshare fresh
network/PID namespace; only lo interface, no external default routes,
no DNS or public traffic. It creates newly isolated public fixture
durable node state with exact genesis and previously recorded partial
evidence, connects the original native P2P test peer and verifies
actual matching Pong. The distinct wallet client observes real connected
peer and the same genesis-only unsynced state; after physical peer
disconnect it observes zero peers, and balance is still unavailable.
The state marker/lifecycle are checked independently by the test
harness against exact retained source fixtures, not derived from client
RPC responses. All non-lifecycle files unchanged, checked clean shutdown,
listeners gone. See actual verification logs. No production socket
session or executable binaries required for source-only publication.

    ./test.sh

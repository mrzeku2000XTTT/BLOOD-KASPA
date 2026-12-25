# Native Blood genesis-serving P2P endpoint

An actual standalone native Blood gRPC P2P **server** on the pinned
Kaspa service route /protowire.P2P/MessageStream. It derives its one
known TN10 genesis from the existing authenticated configured genesis
bootstrap and serves a conservative read-only subset. It is not a full
peer/node, general sync server, gossip relay, miner, wallet, or live
network service. No post-genesis admission, transaction operation, funds
or external peer.

## Native state and exact serving wire

Startup calls genuine kaspa.genesis_bootstrap.bootstrap(.Testnet10)
with canonical pinned source genesis, verifies its immutable header hash,
actual coinbase and Merkle root, empty MuHash commitment and zero UTXOs.
The server derives a native BlockHeader protobuf from the authenticated
canonical Header: no parent levels at genesis, exact root/commitment/
timestamp/target/nonce, zero work and score, pinned pruning field. The
existing decoded canonical single-coinbase BlockBody fixture is used to
build complete BlockMessage; re-decode the actual native-generated
header/body transport and require exact genesis header and transaction
preimages before creating private Genesis state. No canned full-block
reply or peer-derived hash authority is loaded. The expected public
genesis hash is independently checked before opening a listener.

Explicit supported read shapes with bounded protobuf parser and exact
response route echo:

- RequestIBDChainBlockLocator field53 -> field54: no bounds, or both
  bounds equal known genesis. Exactly one configured genesis locator
  hash; no non-genesis chain claimed.
- RequestHeaders field45 -> DoneHeaders field43: exact known genesis
  low=high, no descendants/chunk. RequestNextHeaders not supported.
- RequestIBDBlocks field26 -> IbdBlock field13: one exact known genesis,
  explicit nonzero route. Actual canonical full genesis block.
- RequestBlockBodies field58 -> BlockBody field57: one exact known
  genesis, explicit nonzero route. Actual canonical coinbase body.
- RequestRelayBlocks field10 -> BlockMessage field2: one exact known
  genesis, explicit nonzero route. Same authenticated full block,
  read-only response to request, not announcement/gossip.
- RequestBlockLocator field46 -> field5: known genesis high and bounded
  1..512 limit, exact one-hash local locator.
- RequestAddresses field6 -> Addresses field1: empty payload (no
  addresses advertised or requested from arbitrary sources).
- Ping field16 -> Pong field17: exact ordinary nonce.

Every other payload is refused by default; malformed route/shape and
unknown hash cannot elicit data. No transaction requests, block
submission/announcements, pruning proofs, UTXO, peer discovery,
arbitrary hash/dag, or post-genesis state.

## Native actual handshake and process bounds

Actual official Blood HTTP/2/gRPC implementation (verified pinned Blood
0.0.22 Git blobs). Native server sends genuine own Blood lab Version
with TN10 identity, transaction relay disabled, no fabricated official
Rust user-agent. Version and Verack can arrive in either order; both
validated before Ready; require peer Ready before reads. Reject duplicate
or out-of-phase messages, wrong network, self/unsupported version and
subnet policy. Negotiated version is minimum of supported actual peer
and local advertised protocol (10/11). Send one real Ping nonce150
after handshake, require matching Pong before clean normal half-close.
In probe mode used for optional genuine Rust requester, finish only
after matching Pong; no fake block inventory to provoke requests.

One explicit local IPv4 listener at OS-assigned ephemeral port, backlog
one, single stream, bounded identity/gzip input and identity responses, 512 byte decompressed message, 16 read
requests, 16 KiB body and 32 KiB buffers. Bounded 7s accept, 10s
connection polling; independent client 2s connect/6s call. CLI accepts
only explicit role, 10/11, fixed diagnostic mode, numeric local port
where applicable, never arbitrary host or address. No external service
or daemon kept running.

## Independent expected bytes

Original pinned v2.3.0 protobuf schema via protoc creates nine exact
canonical request/reply pairs. The first five (locator, headers done,
IBD block, split body, ordinary relay) are additionally byte-identical
to earlier actual isolated official Rust reference captures; tests
compare real server-generated outputs, not cached source responses.
Bounded locator, empty addresses, no-bounds/bounded genesis range and
max-u64 Ping/Pong controls use exact pinned fields. Native separate
Blood client verifies actual header/message routes and payload bytes,
keeps own peer identity, checks real challenge and early/unknown/
wrong-network/forbidden/budget errors.

Optional checksum-pinned real official Rusty Kaspa requester is started
with exactly one explicitly known local Blood server via --connect,
which invokes client-only mode, no inbound listener, no public peer discovery, no RPC, no UPnP, isolated namespace,
one outbound local peer. It performs real handshake/keepalive against
Blood; do not induce fake non-genesis inventory or mining just to
cause block requests. Its actual observed log evidence, not a guessed
full sync or block retrieval, is retained. Separate native Blood client
is the actual genesis-read requester for full nine exact reply cases.

## Source and reproduce

Pinned Rusty Kaspa v2.3.0 commit
[2607c4629fe3eddad4e957247c6955358fc96e04](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04),
P2P schema, protocol/flows/src/v10 request handlers and pinned native
Blood gRPC runtime. No modified prior source. Source-only test package.
Use verified Blood 0.0.22 and staged Clang19, original protoc and optional
exact previously verified official reference ZIP:
```sh
export TMPDIR=/absolute/private/workspace-scratch
mkdir -p "$TMPDIR"
python3 verify_server.py --blood /verified/blood --native \
  --reference-zip /verified/rusty-kaspa-v2.3.0-linux-amd64.zip --receipt VERIFICATION.json
```
All native peer processes run only inside fresh user/network/PID namespace,
loopback only, sanitized temporary HOME/data dirs, no external routes;
exact reference archive/ELF checked before optional actual reference
launch. Official daemon is a disposable verification oracle only,
not shipped/called as an engine by Blood server. No build cache, daemon,
binary, data or test scratch retained.

## Recorded verification and real protocol fixes

**Blood check OK, zero lint findings; 3/3 pure VM and 3/3 native unit
tests.** Actual standalone native executable 2,255,856 bytes (SHA-256
in receipt). **8/8 separate native Blood server/client process cases**
passed: v11 and v10 both nine exact response pairs; wrong network;
early data before Ready; unknown block; forbidden transaction request;
17th request exceeds budget; and actual gzip-compressed native client
with all nine exact response pairs. Invalid nonnumeric destination
refused rc3. All actual server/client processes closed rc0 and observed
expected statuses.

**2/2 genuine independent official Rust requester scenarios passed**
after closing real interoperability gaps. Actual pinned v2.3.0
checksum-verified daemon negotiated both v11 and v10 against Blood
native serving endpoint, official reference logs independently
confirmed corresponding P2P flow registration and real Ping nonce150
receipt. Blood and official Rust processes distinct PIDs, clean exit0;
sole expected Blood IPv4 listener verified during requester attempt,
no nonlocal interface or route. Rust pinned Ping flow responds with
matching Pong; exact reverse Pong bytes were not independently
captured, so the receipt marks that inference explicitly. No actual
Rust ancestor/data request observed (no non-genesis inventory was
fabricated). All read-serving pairs independently exercised by separate
native Blood requester processes.

Initial attempts taught two genuine compatibility details, retained
as separate measured failure receipts:
- The legacy usage text mentions --nolisten, but actual pinned CLI
  rejected it. The exact current source connect-only mode itself forces
  no inbound/outbound discovery targets, no DNS seeding, and a
  client-only adaptor. Actual help confirmed --connect; corrected
  requester uses explicit sole local address and no unsupported flag.
- Official Rust outbound tonic client sends gzip-compressed gRPC by
  default. Our original identity-only server refused its genuine
  HTTP/2 stream. The pinned official Blood gRPC runtime already has
  only Identity/Gzip negotiation and bounded decompression with exact
  max output. Server now permits the runtime-supported bounded gzip
  receive path but replies identity. Actual independent native client
  uses explicit gzip and checks all nine exact reply bytes, and real
  official Rust requester successfully negotiates both protocol
  versions. No unbounded inflater or external implementation added.

`VERIFICATION.json` records actual measured final native and genuine
reference processes/namespace scope. `INITIAL-LEGACY-FLAG-REFUSAL.json`
and `SECOND-GZIP-REQUIRED.json` record the prior real observed
interoperability blockers, not positive results. The final receipt's
reference metadata verifies real official version/help and sole
client-only local connection. Thirty new exact source fingerprints,
all inherited 46 checkpoint provenance + actual captures and verified
official 158 Git blobs, 7 adaptation and 6 snapshot checks. No
compiler binary, daemon, test DB or temporary build scratch retained.

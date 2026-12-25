# Actual isolated known-genesis relay receive vs strict archive intake

A standalone native Blood executable uses the verified official native
Blood HTTP/2 gRPC runtime and actual isolated Rusty Kaspa v2.3.0 reference
to retrieve the known configured TN10 **genesis** by the ordinary relay
read request. The same executable then closes its actual P2P connection
and compares the real received frames to the actual separate bounded
current-era archive relay-intake state. The archive plan never enters
transport. No public peers, arbitrary block request, sync, transaction
announcement, mining, funds, broadcast, or non-genesis admission.

## Real wire path and precise trust domains

Pinned upstream v10 protocol/flows/src/v10/blockrelay/handle_requests.rs:
dequeues RequestRelayBlocks and request ID, calls consensus's
async_get_block(hash), responds with BlockMessage and the exact echoed
request ID. This is a read-only known-block retrieval. The fresh reference
never announces genesis as a new sink and no fabricated invocation or
test-transport mock is needed.

Actual native Blood client does ordinary v10 or v11 Version/Verack/Ready,
then fixed four genesis proof requests (locator53→54, empty header
range45→43, IbdBlock26→13 route23, body58→57 route24). Actual raw
genesis envelopes directly authenticate the existing sealed checkpoint.
Only after its success, the verified typed peer-sync codec encodes two
separate RequestRelayBlocks field10 requests for exact configured
genesis, nonzero routes 400 and 401. No current-era archive IDs sent.
The native reader requires genuine field2 BlockMessage, matching
response_id and request_id zero, then uses actual full block transport
decoder and compares exact canonical header, header identity, actual
coinbase preimage, ID, full hash and Merkle root to the just-received
and authenticated full genesis response. Does not claim genesis passes
the current-era archive target/header rules. The original six received
envelopes are emitted only after success; no cached capture fallback.
Any actual route/type, body/root/identity or known checkpoint failure
stops retrieval.

The actual P2P channel is closed **before** comparison with the offline
scheduler intake; the comparison function has no network service or
transport handle.
A separate real current-era archive proof bundle containing its actual
child row8 opens the unchanged DAG agent's strict
kaspa.tn10_relay_intake session. That independently verified planner
has one genuine outstanding archive parent row7 on route400. The
numeric route overlap is intentional for a cross-domain negative:
- Actual reference genesis relay field2 route400 passes wire shape,
  but the strict archive adapter returns WrongIdentity, because the
  pending candidate is a different real current-era header.
- Actual reference genesis relay field2 route401 returns WrongRoute.
- Actual original reference IbdBlock field13 route23 returns
  WrongResponseType. None creates an archive receipt or changes the
  outstanding state.
- Separate independently protobuf-reconstructed actual row7 **archive
  fixture** (not obtained over reference wire) is the exact outstanding
  identity. It passes actual bounded fixed PoW/header and body Merkle
  gates of the prior intake module and creates one **staged evidence**
  receipt, explicitly not revealed/accepted/historical authority.
  Duplicate route then returns RouteClosed. Existing opaque frontier
  plan pin remains unchanged; live admission count remains zero.

The real captured genesis is not inserted as a current-era archive
member or given a fabricated PoW receipt. Existing archive intake
supports version/current-era header bounds and intentionally excludes
genesis. The separation is necessary; matching an echoed route alone
does not authorize a different block.

## Source and reproduction

Pinned Rusty Kaspa v2.3.0
[2607c4629fe3eddad4e957247c6955358fc96e04](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04):
protocol/flows/src/v10/blockrelay/handle_requests.rs, v10/mod.rs,
original P2P messages and p2p.proto. Existing actual isolated P2P
combined helper functions included unchanged in staged build up to the
entry declaration; official verified Blood runtime source, actual
checkpoint and DAG proof scheduler/intake sources reused. Independently
encoded archive response from the DAG agent's exact source fixture,
and independent protoc original genesis wire oracle. New production
source has no prior test-capture function; staged test-only fixture
sources excluded before executable build.

Verified Blood 0.0.22, staged Clang19, original protoc,
checksum-pinned official v2.3.0 Linux AMD64 reference ZIP:
```sh
export TMPDIR=/absolute/private/workspace-scratch
mkdir -p "$TMPDIR"
python3 verify_relay.py --blood /verified/blood --native \
  --reference-zip /verified/rusty-kaspa-v2.3.0-linux-amd64.zip --receipt VERIFICATION.json
```
Harness verifies exact official archive digest/size, extracts only
verified reference daemon, then launches it and the Blood executable
in a fresh user/network/PID namespace, only loopback, no external
routes, sanitized temporary HOME/DB, no official RPC, outbound peers0,
no DNS seed, UPnP off. No downloading by harness, no public peer.
Previous source packages remain untouched. No compiler binaries,
daemon, test database or scratch retained in this package.

## Recorded verified result

**3/3 VM, 3/3 native unit tests, check OK and zero lint findings.**
Native standalone Blood executable built 2,372,208 bytes (SHA-256 in
receipt); **2/2 real isolated reference scenarios passed**, v11 and v10.
Each actual reference sent six genuine raw responses, including
two genuine ordinary field2 genesis relay responses at routes 400/401.
Both relay frames are 232 bytes, independently protobuf encoded
and actual exact match on both protocols:
- route400 SHA256
  0b960d05059353a3c92714ce4c41900fe6a3f13dd217796c3541b76bc1a996b0.
- route401 SHA256
  43a714d2e7f8d72135a88b5c88ab06f24e21652293c77993fa12bca3e60c8637.

Reference logs independently confirmed correct negotiated P2P protocol,
actual header/full-block/body genesis requests, exactly two actual
ordinary relayed genesis responses and clean reference shutdown. Native
same-process comparison verified actual route400 WrongIdentity,
actual route401 WrongRoute, actual IbdBlock WrongResponseType,
separate archive fixture exact StagedOnly and closed duplicate route,
unchanged plan, no historical authority, no live admission. Client and
reference distinct PIDs, both rc0, no external interfaces/routes, PID1
namespace preflight and after-children isolation checks. Invalid
destination CLI refused rc3. Receipt contains all 12 actual wire
responses and exact scope; 28 new source fingerprints plus all inherited
checkpoint/frontier and official Blood source verification. Reference
archive and all binary/cache/test scratch excluded.

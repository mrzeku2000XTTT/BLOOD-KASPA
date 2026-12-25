# Combined real native P2P genesis -> authenticated RPC checkpoint

One compiled native Blood executable obtains the actual four genesis
responses from checksum-verified official Rusty Kaspa v2.3.0 fresh TN10
reference via local P2P gRPC, closes that P2P stream and channel, passes
the exact received in-memory raw envelopes directly into the corrected
RPC genesis adapter, and only then starts the native read-only RPC
listener. There is no saved capture, genesis fallback, bootstrap-file
input, extra process holding state, JS/FFI Rust node in the Blood
executable, external peer, sync or non-genesis admission.

The official reference daemon is an isolated disposable test oracle,
not a dependency shipped as an engine. Both actual v11 and v10
P2P negotiation checked against official node Version/Verack/Ready and
network identity. Fixed read-only actual P2P messages: full IBD locator
53→54 route0 (exact one pinned genesis), zero-length header range
45→43 route0 (no descendants), full IBD Block 26→13 route23, split body
58→57 route24. Actual raw received envelopes retained, not re-encoded.
No actual block/transaction announcement, address discovery or mining.
Respond only with empty Addresses when requested and ordinary Pong.

The previously verified native sealed checkpoint validates exact
genesis locator/ranges, body/full block identity and Merkle commitment,
empty genesis UTXO MuHash, and native genesis bootstrap; corrected
RPC adapter derives local count estimates (0/0) and actual genesis
DAG/sink from that sealed witness and retains the authenticated one
stored genesis. The additional fixed archival evidence candidate is
the same unadmitted public block as previous RPC proof; routed through
actual queue independently and remains unavailable. No post-genesis
authority or simulated chain.

The RPC listener is opened only after successful real P2P retrieval,
closure, and in-memory checkpoint seal. Fixture-only capture function
in separate unit-test sources is removed from staged native executable
build, and never used by the runtime. The runtime only contains the pinned
public genesis identity (for the read requests), fixed archive evidence
fixture, and existing validators. It emits actual four raw response
markers after sealing and same-PID checkpoint/readiness markers.
Independent client checks actual RPC responses against previous exact
14-vector parity oracle. Read-only methods and deny rules unchanged,
including explicit unsynced and no general RPC/SDK compatibility claim.

## Measured proof

Blood 0.0.22: check OK, zero lint findings, **4/4 VM and 4/4 native
unit tests**. Tampered/swapped capture and wrong routes reject; sealed
genesis keeps stored one versus 0/0 estimate even with actual archive
evidence, fixed canonical requests/CLI verified.

**Three actual isolated combined-process cases passed**:
- P2P v11 real official Rust reference, four actual raw responses
  independently identical to pinned protoc oracle and earlier actual
  capture. Same combined Blood PID started RPC after in-memory seal.
  Independent curl/nghttp2 h2c client received all 14 exact expected
  RPC message records (1,557 bytes, SHA256
  `3674674679c5b43ce6ab91c127703ae2de31712b63cde67da31bb7bdf4d69361`,
  HTTP/2 200 grpc-status0).
- P2P v10 same actual reference and raw/response checks; independent
  14 exact RPC responses match.
- P2P v11 actual fresh read+seal then forbidden empty write-method
  RPC request to the Blood lab refused with grpc-status12 and zero
  response payload. No transaction created.
- Negative CLI nonnumeric host refused rc3 and no listener; valid local
  port with no reference peer returned rc1 and produced no capture,
  checkpoint or RPC readiness marker, no listener. No static fallback.

Fresh isolated user/network/PID namespace (inner harness PID1), only
loopback, no external routing, explicit temporary HOME/config/DB,
fixed reference P2P localhost port, no official RPC, outbound peers0,
DNS seed/UPnP disabled. Actual reference P2P flow/header/full-block/body
request logs independently confirm all three real reads and clean
reference exit0. Combined process and separate curl client exited0;
local listeners verified before/after and same PID evidence checked.
`VERIFICATION.json` preserves actual raw response bytes and receipts.
Unit counts in `TEST-VERIFICATION.json`; 18 new source fingerprints and
all inherited source/official runtime receipts verified. No binary,
archive, DB, cache or test scratch retained in this package.

## Reproduce

Previously verified Blood 0.0.22, staged native Clang19, original
protoc3.13, official pinned Linux AMD64 release ZIP and system curl
with HTTP2 support:
```sh
export TMPDIR=/absolute/private/workspace-scratch
mkdir -p "$TMPDIR"
python3 verify_combined.py --blood /verified/blood --native \
  --reference-zip /verified/rusty-kaspa-v2.3.0-linux-amd64.zip --receipt VERIFICATION.json
```
The harness verifies the exact official ZIP digest and extracts only
verified kaspad. Does not download or connect to external peers; runs
only inside fresh namespace. Source references are the pinned Rusty
Kaspa v2.3.0 commit
[2607c4629fe3eddad4e957247c6955358fc96e04](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04),
original P2P/RPC schemas and inherited source-pinned checkpoint and
corrected RPC parity modules. No prior source modified.

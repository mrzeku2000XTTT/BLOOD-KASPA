# Measured genesis-only RPC compatibility correction

A separate native Blood read-only adapter built on the preceding actual
reference comparison. The original verified RPC lab and all its tests
and native process receipts remain intact. No false full Kaspa API, live
sync, live-chain DAA walk, or post-genesis consensus claim.
GetDaaScoreTimestampEstimate 1096 is forwarded unchanged to the genesis
lab. That lab answers from the authenticated TN10 genesis sample only.
The interval is the verified TN10 block target. The mainnet 16-point
table is not used. Extreme scores stop at the u64 maximum.

The previous actual mixed-node reference proof measured official
Rusty Kaspa v2.3.0 fresh TN10 GetBlockCount 0/0 while our prior lab
reported one authenticated stored genesis block/header. It also measured
full reference genesis DAG fields (our prior lab returned Unimplemented),
and typed GetSubnetwork RPCError "Not implemented" (our previous lab
returned gRPC Unimplemented). This adapter fixes these three exact
observable differences in the sealed genesis-only class, preserving all
other earlier reply fields and conservative read-only safety behavior.

## Actual derivation, not static reply playback

The adapter calls previous `kaspa.rpc_lab.initialize`, which verifies
the complete actual captured genesis reference transcript and creates the
actual authenticated admission queue. It separately rederives the
sealed genesis bootstrap from the real captured block and body bytes.
Checks require configured TN10, verified empty state, zero UTXOs;
retention-period root, pruning point, selected-chain position, virtual
selected parent and sole virtual parent all exactly this genesis, index
zero. No arbitrary caller-provided score, target, parent or pruning
authority. Source state is immutable and private.

- `estimates` applies pinned ordinary Rust estimate formula
  `virtual_score.saturating_sub(retention_period_root_score)` for block
  count, and `max(header_tip_score,virtual_score).saturating_sub(root_score)`
  for header count. The authenticated retention/header-tip IDs both equal
  configured genesis and their score is verified genesis DAA. Actual
  output is 0/0, separately records stored trusted genesis count = 1.
  Neither an archived but unadmitted candidate nor queue observations
  count toward the estimates; they cannot move the header tip.
- GetBlockDagInfo emits official `kaspa-testnet-10` identifier, exact
  calculated counts, sole authenticated genesis tip, virtual parents,
  pruning point, sink, virtual DAA and PMT from verified metadata.
  The existing exact compact-target magnitude decoder and pinned public
  max-difficulty constant compute the ratio from scratch, encoding true
  IEEE754 f64 LE. At verified genesis this is 65536.00781250093;
  exactly matches official live response bytes `400000200000f040` and
  PMT 1633687894966. No full graph or arbitrary timestamp/window
  derivation is inferred.
- GetSubnetwork validates only exact bounded canonical 40-lowercase-hex
  subnet identifier input and returns the same typed RPCError
  "Not implemented" as the source reference. No subnetwork data or
  mutation is implemented; malformed nested input still refused.
- Every other method delegates the original exact read-only driver.
  No new wallet, peer, fee, mining, submission, shutdown, notification
  or external network operation. The lab still returns explicit false
  sync/indexed state, own version and API version/revision 0/0,
  and intentionally omits verbose data in the optional GetBlock fields.
  The actual core genesis header and coinbase remain verified, but this
  is not full reference GetBlock verbosity or official SDK compatibility.

## Exact fixture and process verification

The actual official Rust reference response wire bytes are from
`../node-rpc-rust-reference/VERIFICATION.json`, captured in the earlier
real isolated mixed process proof. Three expected corrected response
bytes are also independently regenerated using original v2.3.0 protoc
schema, actual public genesis source and precise arithmetic; all three
match actual captured reference bytes exactly. Remaining eleven
independent prior vectors were verified against the actual earlier live
Blood server responses and remain unchanged here (including refusal of
a genuinely queued archive candidate). Tests do not inject those desired
reply bytes into the server; only its actual native field computation
produces output.

Pure VM and native unit cases verify exact 14 replies with actual
archive evidence held but not trusted, estimator local stored count,
new corrected responses, max uint64 request ID, invalid inputs,
denied routes, and capture tampering.

The standalone native server uses verified official Blood gRPC runtime,
literal IPv4 loopback ephemeral listener, one stream, maximum 4 KiB
message/16 calls/32 KiB HTTP2 body/64 KiB buffers, explicit accept and
connection time bounds. No arbitrary bind hostname or public port.
Reuses prior immutable protocol source byte-for-byte in a test-only pure
dependency manifest (unrelated native executable and test sources
excluded from that staged dependency). The previous packages are not
edited. Python and independent curl/nghttp2 are only verification
harness; server itself is Blood.

Pinned primary sources: Rusty Kaspa v2.3.0
[2607c4629fe3eddad4e957247c6955358fc96e04](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04).
`consensus/src/consensus/mod.rs::estimate_block_count`,
`consensus/core/src/config/constants.rs`,
`rpc/service/src/{service,converter/consensus}.rs`,
`rpc/grpc/core/src/convert/message.rs`,
original RPC protobuf schema. Earlier `genesis-bootstrap` and
`core-workspace/pow/target.blood` source are hash-pinned.

Reproduce source-only with verified Blood 0.0.22, native Clang19,
original protoc3.13, independent system curl HTTP/2:
```sh
export TMPDIR=/absolute/private/workspace-scratch
mkdir -p "$TMPDIR"
python3 verify_parity.py --blood /verified/blood --native --receipt VERIFICATION.json
```
Harness reads the earlier actual public reference capture; no official
Rust binary required/shipped and no external connectivity. Native
execution occurs in fresh user/PID/network namespace, only lo, no
external routes, separate client/server processes, clean shutdown.

### Recorded result

**Blood check OK, zero lint findings, 4/4 VM and 4/4 native unit
tests.** Actual standalone native Blood parity server built
(1,647,280 bytes; SHA-256 in receipt), and **2/2 separately launched
independent curl/nghttp2 native process cases passed**. Valid HTTP/2 h2c
request stream with all fourteen messages received byte-identical
precomputed independent expected wire records, 1,557 response bytes,
SHA-256 `3674674679c5b43ce6ab91c127703ae2de31712b63cde67da31bb7bdf4d69361`,
HTTP/2 200 and grpc-status 0. Exactly three response payloads now match
the actual captured official Rust reference bytes; eleven earlier
native Blood replies remain exact. Empty forbidden submission route
received gRPC status 12 and no response payload. No actual transaction
created or sent. Both clients and native servers had separate PID
identities, all rc0, only localhost listener, network isolation checked
again after close. Unit/process measurements and source/file checksums
recorded in `TEST-VERIFICATION.json`, `VERIFICATION.json`,
`SOURCE-SHA256.txt`, and `PACKAGE-SHA256.txt`. Seventeen new source
fingerprints and inherited dependency receipts checked. No executable,
cache or temporary files retained.

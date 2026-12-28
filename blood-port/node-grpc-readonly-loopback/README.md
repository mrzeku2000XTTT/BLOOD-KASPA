# Local read-only Kaspa-shaped Blood gRPC service

A bounded **actual native Blood executable** using the verified official Blood
HTTP/2 gRPC runtime at the original pinned Kaspa RPC service method
`/protowire.RPC/MessageStream`. The request/reply envelope and message
fields are independently checked against original Rusty Kaspa v2.3.0
protobuf schema. This is a local **genesis-only laboratory**, not a full
node, public server, Rusty Kaspa API replacement, synchronized chain,
wallet, production service or authorized real funds interface.

## Native state and scope

The process startup verifies the four actual captured public TN10 genesis
reference responses via prior `peer-block-delivery-driver` and sealed
`genesis-bootstrap`. Genesis canonical header and coinbase are decoded
from those previously captured real messages and converted to RPC fields
in Blood. The expected local UTXO commitment and zero count are verified,
not taken from a generated mock.

Startup also feeds one complete real public archived TN10 historical
header/body (c994f1...a24b, from the same verified archive as the delivery
driver) through the actual admission queue, runs real header proof/body
isolation and confirms WaitingHeaders. The body is evidence only, its
identity never creates trusted status. The native RPC service exposes
only the authenticated genesis checkpoint. A request for the actual
archived candidate returns a typed RPCError for missing authenticated
context rather than a fake admitted block.

The server has fixed identity-only encoding, one stream per process,
bounded request count, and an exact allowlist of ten methods:

| Request | Response | Verified local semantics |
|---|---|---|
| Ping 1088 | 1089 | Actual transport reply |
| GetCurrentNetwork 1001 | 1002 | `testnet` network type; suffix is only in server info as in original Rust conversion |
| GetInfo 1063 | 1064 | Explicit `Blood 0.10 genesis-only lab`, message IDs supported, no sync/UTXO index/notification support; no fabricated peer identity |
| GetServerInfo 1092 | 1093 | Same lab version, `testnet-10`, actual initial virtual DAA score zero, false unsynced/indexed flags |
| GetSyncStatus 1094 | 1095 | False (normal proto3 omitted default) |
| GetBlockCount 1033 | 1034 | 1 authenticated local block + 1 header; never includes observed archive candidates |
| GetSink 1012 | 1013 | Local configured genesis identity, not live tip |
| GetSinkBlueScore 1054 | 1055 | Actual configured genesis score zero |
| GetBlock 1025 | 1026 | Verified genesis canonical RPC header and optional actual coinbase; missing/blocked candidates return typed RPCError field 1000. High-parent and 61-level projections stay refused. The 4096-byte cap is not raised |
| GetDaaScoreTimestampEstimate 1096 | 1097 | TN10 authenticated genesis DAA 0 at 1633687894966. Each later score adds the verified TN10 `target_time_per_block` (100 ms). The mainnet 16-point table is not used. More than 32 scores is a typed RPC error. A product or sum past the u64 maximum becomes that maximum. Field tag 0, a field above 2^29-1, and field 1 on a wire other than 0 or 2 are malformed |

GetBlock response omits optional verbose data rather than invent
difficulty, transaction compute mass, children, selected-parent history
or accepted-chain metadata. The nested header and transaction fields are
independently exact for this genesis subset, not an assertion of every
Rust server projection convention. The explicit local count/sink are **not**
global estimates or synced virtual state. RPC API version/revision remain
zero instead of impersonating the official complete 1/1 schema API.
An official SDK performing version checks may reject this compatibility
lab; no general official client compatibility is asserted.

All other methods (including submission, shutdown, subscriptions, mining
templates, UTXO/balance queries, fees, peer mutation and complete DAG
queries) are refused before interpreting nested payload, via gRPC
Unimplemented. No wallet/keys/address operations. The KaspadRequest decoder
checks exactly one bounded payload, optional uint64 request ID echoed
exactly (including max u64), valid lengths/canonical varints, duplicate
field rejection, and strict GetBlock canonical 64-character lowercase
hex with optional bool 0/1. Unknown/unimplemented methods cannot bypass
the allowlist. Invalid envelopes/nested payloads produce InvalidArgument;
oversized messages and exhausted budget fail ResourceExhausted. Unknown
method path fails Unimplemented. Unknown/blocked block is a typed
RPCError on the same reply field rather than stream termination.

Local limits: 4 KiB message, 16 calls, 32 KiB HTTP/2 body, 64 KiB transport
buffers, one local ephemeral IPv4 listener with backlog one, bounded
4-second accept and 8-second connection polling, 2-second client connect
and 4-second RPC deadline. The server command never accepts an address
or supplied port; the client only accepts a numeric local ephemeral port
(1024–65535), literal 127.0.0.1, no DNS/routing to arbitrary hosts.
No persistent daemon, actual peer/node connection, mining, broadcast,
transaction construction/signing, publication, or downloaded external
service.

## Source

Rusty Kaspa v2.3.0 pinned commit
[2607c4629fe3eddad4e957247c6955358fc96e04](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04):
- `rpc/grpc/core/proto/{messages,rpc}.proto` defines exact stream path,
  envelopes, IDs and field layouts.
- `rpc/grpc/core/src/convert/{message,header,block,tx}.rs`;
  `rpc/core/src/model/hex_cnv.rs`: exact conversion/hex semantics.
- `rpc/service/src/service.rs`: read methods, true status and full-node
  semantics; `rpc/core/src/api/ops.rs`: official API 1/1 (not advertised).
- `consensus/core/src/network.rs`: network type versus full network ID.

Official Blood source and MIT license inherited from verified
`../peer-grpc-transport`: v0.0.22, exact commit
`0d07ddcf89721ce27cff19f8a346029fc0f28937`, source Git blob verification.
The app stages prior source and temporary dependency manifest adaptations
exactly as the delivery/checkpoint harnesses. Existing sources remain
unchanged. The native server is pure Blood plus official Blood runtime,
not a JS or Python RPC adapter. Python **test orchestration only**,
original protoc creates independent expected public request/reply bytes.

## Reproduce

With verified Blood 0.0.22 and staged native LLVM/Clang 19, workspace TMPDIR:
```sh
export TMPDIR=/absolute/private/workspace-scratch
mkdir -p "$TMPDIR"
python3 verify_rpc.py --blood /verified/blood --native --receipt VERIFICATION.json
```
The harness validates original source/fixture fingerprints; builds
temporary native executable, then launches it only in a fresh isolated
user/network/PID namespace (PID1 harness, sole lo, no external IPv4/IPv6
routing, routes re-verified after all children, explicit fresh HOME).
No package binary, cache, database, or temporary request/response files
are retained in this source-only package.

## Recorded verification: both native and independent transport

- Blood check OK; lint zero; **6/6 pure VM tests and 6/6 native unit
  tests**. Twelve independently protoc-generated positive/typed-error
  replies for all nine read methods; nine disallowed method payloads
  refused, ten malformed controls, one oversized payload, corrupted
  genesis, and actual archive-context refusal tested.
- Verified standalone native executable (2,454,192 bytes, SHA-256
  in `VERIFICATION.json`). **7/7 native process scenarios**:
  valid bidirectional stream with all 12 exact replies and OK trailer;
  forbidden empty SubmitTransaction request safely Unimplemented;
  malformed protobuf InvalidArgument;
  wrong service path Unimplemented;
  4 KiB+1 client-side send ResourceExhausted (not a demonstrated raw
  oversize server attack);
  17th request after sixteen exact successful Ping replies receives
  ResourceExhausted;
  idle readiness without connect times out at bounded 4 seconds.
  Nonnumeric destination refused before networking. All six actual native
  client/server pairs are independently launched, distinct PIDs,
  cleanly closed, rc0; idle server rc2 by design.
- **2/2 independent curl + nghttp2 transport tests**. System curl
  8.14.1, nghttp2 1.64.0, real HTTP/2 prior knowledge h2c,
  independently framed binary requests using original protoc vectors.
  One call supplied all 12 RPCs in its request stream; the native
  server emitted all 12 exactly matching length-prefixed binary
  responses (1,220 bytes, SHA256
  `f744e8a61a6491ce95302c80a3672008b3de719c54fa7abd785db93870329a0b`),
  HTTP/2 200 and grpc-status 0. Independent forbidden submission method
  returned HTTP/2 200, grpc-status 12, zero reply payload bytes. This
  proves interoperability with an independent HTTP/2 stack and pinned
  schema vectors, **not** a verified official Rust SDK connection.
- Fresh network and PID namespaces, loopback only, no external route,
  sanitized HOME/config/env, actual process PID and localhost port
  checked, isolation verified after processes exited.
- `SOURCE-SHA256.txt`: 23 exact new fingerprints; prior 52 and 46 source
  fingerprints plus official 158 Blood Git blobs, 7 manifest adaptations
  and 6 local snapshots verified in sequence. `FIXTURES.json` holds full
  independently encoded protocol vectors; `TEST-VERIFICATION.json`
  records unit counts, `VERIFICATION.json` process and isolation evidence.

GetDaaScoreTimestampEstimate was added after that recorded curl run.
A later local loopback client, mode `daa`, compared the genesis score,
score 50, the packed score pair, the empty list, the u64-max score, and
a truncated payload on 127.0.0.1. Mode `valid` still replayed the prior
pinned pairs on a separate process. The Linux unshare curl harness was
not re-run. Historical receipts outside this correction were not relabeled.

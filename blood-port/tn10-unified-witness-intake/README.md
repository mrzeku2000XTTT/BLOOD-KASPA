# Unified node: actual isolated native P2P witness intake

This source-only overlay preserves previously verified unified native
node and dynamic multi-route state machinery. A new explicit command
uses native h2c gRPC `/protowire.P2P/MessageStream` to ingest five
actual raw routed witness responses directly into the same native node
process and real durable candidate store. No Python data-plane transfer
or response files are passed to consumer; no response provider package
or reply payload bytes are linked into the consumer. The producer is
independently compiled in a separate source workspace from the actual
public 24-header capture adapter.

This is strictly a loopback **captured-fixture service**, not a live
public peer or real IBD claim. Local producer only serves exact
independently known original public observed header/body bytes with
explicit replay route metadata, not original live packet capture.
Full current predecessor history, accepted-past UTXOs and current
pruning authority remain unavailable. Current admission, active current
UTXOs, historical live-route transmission and sync status remain false.

## Reproduction
Run `./test.sh` with pinned Blood 0.0.22, native Clang/LLVM 19.1.7,
protoc and capability to create a **fresh loopback-only network and PID
namespace**. The script checks exact prior unified source ledger, builds
consumer and distinct verified producer, materializes prior independent
public source fixtures, creates a pinned request-only plan, and runs
actual process/network and persistent-receipt verification.

Use prior `--offline-acquire PREFIX ROSTER ROSTER_SHA init`, then
`batch-seed` and `batch-body` for source19 and original target23.
With explicit local-only producer listening on 127.0.0.1 ephemeral port:

```
blood-unified-witness --offline-acquire PREFIX ROSTER ROSTER_SHA \
  batch-fetch LOOKAHEAD_PIN PORT REQUEST_PLAN_FILE PLAN_SHA \
  --isolated-loopback-witness
```

The request plan contains no reply payload; binary magic `KBNWIT01`,
u16 little endian count1..32, each record route u32, exact id32, request
size u32, exact canonical RequestRelayBlocks envelope bytes, independently
known reply SHA256 bytes32. Max65536 total, request up to4096. No duplicate
IDs, no noncanonical request or target mismatch. The outer file SHA is
supplied independently; all bytes read bounded nofollow.

The node checks actual recovered selected dependency from opaque
multi-route status and exact field10 route/id before opening any
socket, and again before each request. It uses only literal
127.0.0.1 with no public network destination, exact dedicated witness
agent and ID, protocol11/testnet10, Version/Verack/Ready and Ping/Pong271.
Each received raw field2 response must match the independently pinned
reply SHA and actual route. Before applying it the process reopens
the exact persisted prior source/phase/lifecycle, and the actual existing
multi-route verifier revalidates exact canonical header, body, fixed
PoW, route and durable plan. Each verified event durably commits
separately; if a later transport step fails, earlier verified committed
receipts remain durable, never automatically rolled back.

Correct five-response stream cleanly half-closes. Independently verified
source expansion and subsequent read-only status use previous
`batch-expand`/`batch-status`. Explicit historical route IDs do not
become permission to contact live peers. The previously published
unified source packages and binaries are unchanged.

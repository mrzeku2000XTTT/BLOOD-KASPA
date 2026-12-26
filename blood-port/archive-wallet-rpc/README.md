# Native local root-pinned historical wallet RPC

A distinct **read-only archival service**, not a current Kaspa wallet or a successful response from the normal Kaspa RPC endpoint. It combines the previously verified original archival index/immutable physical storage and the pinned official Blood HTTP/2 + gRPC runtime. It uses the existing targeted original row4996/5000 proof and durable root recovery path, avoiding repetition of the expensive full 5,000-row archival replay. No previous package was changed.

## Explicit historical wire contract

The new schema is archive_wallet.proto, package blood.archive.v1, service WalletArchive, method Query. Path:

    /blood.archive.v1.WalletArchive/Query

It uses a bidirectional gRPC stream on ephemeral 127.0.0.1, with no DNS resolution, external listener or default route. It **does not implement protowire.RPC/MessageStream**. The distinct current node still has its previous honest unsynced/current index refusal; archival results never stand in for current wallet balances.

Every request requires the original archive row, exact 32-byte original UTXO root and exactly one operation: summary, balances or ordered UTXO page. An optional request ID is preserved, including zero and maximum u64. A successful reply echoes that row/root, original block ID and header DAA, raw UTXO count and total, historical_only=true, current_balance_available=false and current_authority=false. The two false flags are canonically omitted as protobuf defaults; independent protobuf decode verifies the historical flag and absence of current authority. No maturity, ownership, spendability or circulating-supply claim is made.

The custom contract is deliberately not claimed as an official Kaspa historical RPC or a drop-in current SDK wallet. Address/UTXO amounts are historical raw sompi with no float conversion. Balance lists preserve address order and duplicate requests; absent canonical Devnet addresses have zero raw historical rows. Pages use the previously verified original Kaspa script key and DAA/outpoint ordering with inclusive range and root/query-bound next-token/next-cursor. A cursor from a different root or altered query does not succeed.

Strict parser: canonical minimal varints; known fields/wire types only; duplicate singular fields and oneof choices rejected; valid UTF-8; bounded nested fields; 4,096 bytes/request, 64 repeated addresses, 256 entries/page, 65,536 bytes/reply, eight requests/connection, one stream/connection, at most six connections per local process and bounded accept/serve deadlines.

Transport outcomes:
- malformed protobuf or invalid address/bounds/cursor: gRPC INVALID_ARGUMENT (3).
- wrong row/root: FAILED_PRECONDITION (9).
- wrong endpoint including current protowire: UNIMPLEMENTED (12), no purported balance.
- exhausted per-connection request count or response size: RESOURCE_EXHAUSTED (8).

The service has no sign, send, wallet custody, subscribe or write route. It reopens the genuine stored original root at startup and before every accepted connection and checks again before closing. A source root changed while waiting causes refusal before any reply; an already-open stream is a scoped historical root snapshot, not a continuously synchronized current chain view. The query path never creates or mutates stored state. The separate old test-only provisioner creates only disposable verified public archival fixture state.

## Actual native execution

Pinned public archived checkpoint roots:

| Original row | Exact UTXOs | Raw historical sompi |
|---:|---:|---:|
| 4996 | 6,816 | 219,559,999,999,996 |
| 5000 | 6,820 | 219,735,999,999,998 |

The previous pinned archive-index package's independent fixture manifest determines exact address pages and canonical cursor tokens. A separate protoc 3.13 implementation encodes the new custom protobuf request/reply fixtures; Blood's native parser/encoder tests compare bytes. Actual isolated native server processes at both original durable roots and a distinct same-root OS process restart respond to independent curl HTTP/2 clients. Every response is decoded by protoc and compared to exact reference bytes. A test harness separately changes a disposable archived prefix from row4996 to row5000 while its old read-only server is idle, and the server refuses the old pinned view before a response can be emitted. All persisted bytes are compared around the query operations. No current state or live funds are involved.

## Reproduce

Pinned Blood 0.0.22, Clang/LLVM 19, Python 3, protoc 3.13 with experimental optional field support, curl HTTP/2 and Linux user/network/PID isolation support. Reuse source-only upstream public corpus and earlier checkpoint materializers:

    python3 blood-port/cli-replay/fetch_public_corpus.py
    python3 blood-port/historical-indexed-state-replay/materialize.py
    TMPDIR=/path/to/isolated/disk-workspace blood-port/archive-wallet-rpc/test.sh

The runner uses the earlier exact sealed archive address index staged source and independent public fixture provisioner, stages verified upstream Git-blob-pinned native transport plus new archived schema/parser/server, checks 345 staged source hashes, runs pure and native test filters, external privacy probes, then actual isolated loopback native processes. KEEP_WORKSPACE=1 retains the private staged build for inspection. The production binary's command is serve-archive PREFIX ROW ROOT_HEX CONNECTIONS, with ROW 4996 or 5000 and an existing genuine verified public original prefix; this command refuses missing/wrong-root data rather than synthesizing a balance. Native listeners bind only 127.0.0.1.

Not yet a current or public archival wallet deployment, persistent current address/covenant index, current SDK parity, signing or spending. The custom historical endpoint is a local interoperability and read-only authority milestone.

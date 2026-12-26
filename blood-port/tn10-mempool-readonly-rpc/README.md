# Blood native read-only mempool RPC

Two missing official read-only query routes, added to the already verified unified native Blood node without modifying prior modules:

| Official v2.3.0 contract | Request envelope | Response envelope |
|---|---:|---:|
| GetMempoolEntry | 1014 | 1015 |
| GetMempoolEntries | 1043 | 1044 |

The previously verified GetMempoolEntriesByAddresses 1084→1085 continues to work under its existing current-unavailable policy. The new overlay shares the existing wallet/index parser, wire writers, and actual sealed running-node readiness Gate. It does not rely on a caller-provided sync boolean. No active current authenticated pool exists; **all valid current queries return an explicit application error**, not a successful empty list, no archived or “transaction not found” result inferred. No write/submit, mining, signing, or public peer actions.

## Exact request semantics, bounded parser, honest error policy

Pinned upstream sources: [messages.proto](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/rpc/grpc/core/proto/messages.proto), [rpc.proto](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/rpc/grpc/core/proto/rpc.proto), [conversion](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/rpc/grpc/core/src/convert/message.rs), [service](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/rpc/service/src/service.rs), [errors](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/rpc/core/src/error.rs), [transaction converter](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/rpc/service/src/converter/consensus.rs) and [Hash parser](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/crypto/hashes/src/lib.rs).

GetMempoolEntry payload fields txId=1, includeOrphanPool=2, filterTransactionPool=3; GetMempoolEntries includeOrphanPool=1, filterTransactionPool=2. Exact selected semantics:

| includeOrphanPool | filterTransactionPool | Interpretation |
|---|---|---|
| false | false | TransactionsOnly |
| true | false | All |
| true | true | OrphansOnly |
| false | true | Reject: transaction query must either not filter transactions or include orphans |

64-character hexadecimal transaction ID, uppercase accepted and converted to actual 32 bytes. Reject missing/invalid hex ID with explicit local conversion error. The last inconsistent-filter error string matches the pinned Rust error exactly. The upstream actual service can query its own pool regardless of synced status, and its hex conversion error display differs; Blood deliberately returns its own local unavailable/invalid-ID error rather than inventing reference behavior or claiming active pool access. Official protobuf response field 1 entry/repeated entries omitted entirely on errors; field1000 RPCError.message field1 populated; original envelope message id101 preserved including zero/default and maximum u64.

Existing bounded and deliberately stricter protobuf reader rejects unknown/duplicate singular fields, nonminimal varints, invalid wire type, malformed UTF8, noncanonical bool >1, truncation, payload >4096. These malformed payloads fail with proper gRPC invalid argument in native server, not a success or misleading application error. No permissive general protobuf decoder claim.

Generated 13 exact current request/error-response pairs and 11 malformed payload controls: archived public source row688/1984 IDs and one genuine captured current transaction ID are merely query identifiers, not observations of current mempool membership.

## Separate offline archive fixture query and structural projection

A distinct **offline test/review module**, not linked into current RPC node. Uses the actual prior opaque `mempool-validation.Pool`, made from complete prior authenticated public historical roots and checked original signed witnesses. The new view `review_fixture_pool` takes explicit expected root and named flags, optional lookup ID; returns same historical row/root, deterministic ready then orphan records and explicit `historical_only=true`, `current_membership=false`. Wrong root, invalid selection, and fabricated fixture-entry construction refused; no state mutation, no current membership inference. The sealed entry exposes diagnostic ID/full hash/canonical raw bytes, optional calculated fee, orphan flag and exact unavailable outpoints.

- Original row688 signed public transaction, exact earlier root and verified signature, fixture permissive policy ready, fee 1. This is a lab fixture, not a history of observed mempool events.
- Actual original row1984 signed transaction checked first against the earlier complete row688 fixture root, exact outpoint genuinely absent, represented as a **counterfactual** fixture orphan. No fee calculated yet (None).
- Actual row1984 root contains the required original input; prior genuine signature validation and fee1 recheck yields ready fixture again. No fabricated witnesses or actual broadcast.

Three projections produced by Blood `fixture_mempool_entry_wire` reuse the existing RpcTransaction codec with official RpcMempoolEntry fee field1, transaction field3, isOrphan field4. They match independent official protoc bytes built directly from original archive JSON. The unpopulated orphan has zero default wire fee per reference converter; fixture also exposes fee None for lack of calculation. Only a **structural** message without verbose data, not an active Kaspa successful response: upstream converter adds verbose transaction data and this codec intentionally does not. No current KaspadResponse success envelope is emitted or fixture data served via current RPC. Existing source-bound prior fixture helpers are specifically staged for the offline test, never the actual node.

## Reproduction

Pin Blood 0.0.22 and native LLVM/Clang19, Python3, official protobuf compiler (3.13 verified), supported Linux user/net/PID namespace isolation, curl HTTP/2. Original public upstream files/archive via existing project tool:

```sh
python3 blood-port/cli-replay/fetch_public_corpus.py
TMPDIR=/path/to/isolated/workspace blood-port/tn10-mempool-readonly-rpc/test.sh
```

The runner uses exact prior stages and explicit source pins, reconstructs both fixture receipts, materializes pinned public prior corpus as needed, runs check/lint/VM/native tests, constructs actual unified native executable in scratch, verifies separate offline fixture query and two compiler-only privacy probes, then exercises the native request stream in a fresh isolated net/PID namespace. All real sockets are loopback only; no public peer access, no wallet secrets, no live transaction submission. No compiled binary stored in package.

## Verified results

Native current node (genesis and partial candidate generation, same actual lifecycle): 28 exact independent error-only protobuf responses, 6 unchanged prior status/address/mining replies, 2 malformed-stream gRPC status3 outcomes, actual matching Pong, post-disconnect refusal, clean shutdown and byte-identical checkpoint stores except expected lifecycle. VM query tests 3/3, native existing-plus-new wallet index tests 5/5, check/lint clean. Offline archive projection additional native case 1/1, three exact protoc structural payloads, actual ready/orphan/root recheck, no current membership; check/lint clean, external fixture entry fabrication/direct sealed-field access 2/2 refused. Exact receipts and no hidden external activity.

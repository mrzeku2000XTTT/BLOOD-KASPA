# Blood unified TN10 wallet/index RPC and authenticated original archive index

This source-only package adds **eight native RPC request and response contracts** to the existing unified Blood node, with a separate read-only address index over authenticated original Devnet archive roots. It does not implement a current virtual UTXO index or a current wallet balance. It cannot authorize spending, create keys, sign, subscribe, submit, or broadcast.

## Current node: exact wire schema, honest unavailable responses

The pinned Rusty Kaspa v2.3.0 [messages.proto](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/rpc/grpc/core/proto/messages.proto), [rpc.proto](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/rpc/grpc/core/proto/rpc.proto), [request/response conversion](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/rpc/grpc/core/src/convert/message.rs), [cursor conversion](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/rpc/grpc/core/src/convert/utxo_cursor.rs), [service](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/rpc/service/src/service.rs), and [RPC errors](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/rpc/core/src/error.rs) are hashed in the component manifest.

| Official request | Request field | Response field |
|---|---:|---:|
| GetUtxosByAddresses | 1052 | 1053 |
| GetUtxosByAddressesV2 | 1120 | 1121 |
| GetUtxosByCovenantIds | 1122 | 1123 |
| GetBalanceByAddress | 1077 | 1078 |
| GetBalancesByAddresses | 1079 | 1080 |
| GetCoinSupply | 1086 | 1087 |
| GetUtxoReturnAddress | 1112 | 1113 |
| GetMempoolEntriesByAddresses | 1084 | 1085 |

Blood preserves envelope request ID 101, response application error 1000, and RPCError.message 1. It handles canonical typed addresses, explicit optional zero and maximum u64 DAA fields, page limit vs covenant weighted database-operation budget, nested address/covenant cursor fields, script/outpoint conversion and mempool flags. The parser is intentionally narrower than a general permissive protobuf decoder: canonical minimal varints, only the known fields and wire types, at most 64 of each repeated field, 256 top-level fields and 4,096 payload bytes. Unknown fields, duplicate singular fields, noncanonical encodings, invalid UTF-8, truncated nested input or excessively large payload are rejected as malformed; the existing dispatcher maps malformed requests to gRPC status 3. Some invalid typed conversions intentionally have local, not byte-identical upstream, error texts.

For the six index-dependent methods a well-formed request returns the exact original NoUtxoIndex error: “Method unavailable. Run the node with the --utxoindex argument.” This is matching the upstream error contract, **not** an assertion the prototype has a working --utxoindex flag. The pinned service checks NoUtxoIndex before query policy or transitional-IBD gates; this package therefore does not fake successful empty results or run live range queries. Return-address history and address mempool use explicit local unavailable errors. The invalid mempool filter combination uses the pinned upstream explanatory text. No current balance, UTXO entry, cursor, circulating supply, current return address or mempool result is returned.

The stage reuses the existing opaque running-node mining-readiness Gate from the actual native Anchor, with no new status issuer. It refuses if the supplied sealed status reports current virtual authority or synchronized state, because a positive synced contract does not exist here. Existing native node files are unchanged: the eight routing branches are added to an isolated staged copy of the previous verified unified build. Current genesis-only and partial actual recorded generation-6 states are tested independently over native HTTP/2 on loopback with the actual bounded lifecycle and P2P matching Pong.

## Separate offline original archive address index

`kaspa.archive_address_index.bind` accepts an existing sealed `historical_indexed.Bound` and the matching archive-only opaque `utxo_availability.FullState`. It checks root, row, count, scope and bounded records and builds an ordered read-only secondary in-memory index (max 8,192 UTXOs). The CLI uses the existing verified durable archive proof and reopens the exact original local state, recomputes its MuHash, then binds the result to the original source blocks. It does **not** treat the historical archive as current TN10 or claim the user owns any address.

The exact key composition comes from pinned [script_public_keys.rs](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/indexes/utxoindex/src/stores/script_public_keys.rs), [index.rs](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/indexes/utxoindex/src/index.rs) and [indexed_utxos.rs](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/indexes/core/src/indexed_utxos.rs): little-endian script version u16, script length u64 and script bytes, then big-endian accepting DAA u64, raw 32-byte transaction ID and little-endian output index u32. The archive index groups sorted rows by script, uses checked integer sums and binary search within a bucket, and pages by requested address order, inclusive DAA range and an inclusive first-unreturned-entry cursor, corresponding to the pinned original store's limit+1 / pop-last behavior. The exact entire sorted order and amount records at both roots are independently regenerated from original public fixture preimages. The two originals happen to have one script bucket; multi-script traversal logic has not been demonstrated against a real multi-script archive fixture.

Archive bounds: max 64 ordered distinct addresses (duplicates refused for pages to make the continuation unambiguous), max 256 records/page, Devnet canonical supported script-address conversions. Balance list queries preserve duplicates and request order; an absent address receives raw historical zero and zero rows, **not a live balance and not the upstream optional-balance wire model**. The archive-specific 153-byte lowercase hex cursor includes row, root, ordered query hash, script slot, DAA, outpoint and SHA-256 checksum. It is portable for the same root and query, permits changing page size, validates exact membership and rejects mutations/mismatched roots or ranges. The checksum is not a signature/authentication credential. This is a local continuation format with a matching structural nextCursor, not a current network RPC token.

| Original public root row | Exact UTXOs | Raw UTXO total (sompi) |
|---:|---:|---:|
| 4996 | 6,816 | 219,559,999,999,996 |
| 5000 | 6,820 | 219,735,999,999,998 |

Those are historical original Custom450 public fixture data, including immature coinbase outputs. They are not spendability, not active mainnet/testnet results and not necessarily circulating supply; supply is deliberately null. The pinned [supply store](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/indexes/utxoindex/src/stores/supply.rs) is not replaced by summing an arbitrary current wallet or by this historical index. No custody, signing or RPC write path is added.

The separate Blood CLI (not linked to the current RPC server) has three read-only commands:

```text
archive-summary PREFIX ROW
archive-balances PREFIX ROW ADDRESS [ADDRESS ...]
archive-page PREFIX ROW FROM_DAA TO_DAA LIMIT NEXT_TOKEN_OR_none ADDRESS [ADDRESS ...]
```

PREFIX must refer to an existing verified original public archive durable checkpoint; only rows 4996 and 5000 are supported. The fixture provision utility used by tests is a different executable, source-built by the previous exact staging flow, not part of the archive query executable. For a first page use `none`; further pages use the prior returned `nextToken`. Amounts are exact decimal strings in JSON. Invalid state, cursor or query is refused rather than quietly returning zero. Current/unknown/sign/broadcast commands are refused.

## Reproduce

Use pinned Blood 0.0.22 with the verified LLVM/Clang 19 native toolchain, Python 3, official protoc (3.13 tested), curl HTTP/2, and Linux isolated network/PID namespace support. No external nodes, keys or funds. Restore the exact public upstream source first:

```sh
python3 blood-port/cli-replay/fetch_public_corpus.py
python3 blood-port/historical-indexed-state-replay/materialize.py
TMPDIR=/path/to/isolated/disk-workspace blood-port/tn10-wallet-index-rpc/test.sh
```

The stage follows the exact previous native mining/refusal source manifest and exact prior original archive wallet fixture staging; new source-only manifests independently pin all staged Blood production/test files and generated archive dependencies. `KEEP_WORKSPACE=1` retains the isolated scratch build for inspection. Nothing in this package sends network requests to external peers. Python/protoc are independent source test/oracle and transport harnesses only; the parser, native node routing and archival index implementation are Blood.

The independent Python byte-order/index oracle is source-based, not a claim of running the complete Rust RocksDB index or SDK against a synchronized current node. No successful current RPC index result is yet possible until actual current accepted-past/virtual/pruning authority, current UTXO state and an atomic persistent current address/covenant index exist. Current event subscriptions, virtual state reorg updates, general cross-network queries, covenant index, maturity-aware spendability and complete Rust compatibility remain future milestones.

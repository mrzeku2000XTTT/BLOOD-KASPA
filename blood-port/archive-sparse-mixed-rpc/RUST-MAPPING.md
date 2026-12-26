# Original Rust boundary and scope7 historical query adapter

Pinned reference: Rusty Kaspa v2.3.0. This overlay changes only the
provenance-aware read-only query binding. It reuses original Blood archive
validation and retained accepted/sequence receipt projections, not Rust as
a node runtime.

| Official-format operation | Prior exact Blood implementation | Rust behavior / boundary |
|---|---|---|
| GetSink, GetSinkBlueScore; Count and DAGInfo unavailable | archive-dynamic-joint-rpc-stats | Original virtual store. EstimateBlockCount derives from actual virtual DAA/retention, unavailable here. A historical selected hash/score is not a real current sink. |
| GetVirtualChainFromBlock | archive-dynamic-joint-rpc-acceptance | Consensus virtual path + acceptance data, removed in reverse selected order and added forward; accepted transactions by accepting block, original merge groups and bounded budget. |
| GetVirtualChainFromBlockV2, GetTransactionsByAcceptingBlock | archive-dynamic-joint-rpc-populated | Original protobuf optional fields and populated previous-output records; exact original source scripts/amount/DAA and transaction IDs. Current confirmation/covenant inference unavailable. |
| GetBlock(includeTransactions=true) | archive-dynamic-joint-rpc-body | Original RPC block/tx and wire protobuf; archive consensus fields only. Optional live verbose fields absent. |
| GetSeqCommitLaneProof | archive-dynamic-joint-rpc-lane-proof | Original KIP21 SparseMerkleTree::prove and OwnedSmtProof serialization, native receipt-derived one/two active lane leaves, exact selected archive floor206. |
| ReadStats | New explicit private MixedArchiveStats schema | Not an official live Kaspa method: separately typed exact archival counts and scope7 source provenance. |

Prior package RUST-MAPPING.md files and compiled original lane proof
reference receipt contain exact selected upstream file/method references.
No new Rust computation in the Blood process. No current state or
proof adoption from any original archive source, compact MLS, or RPC.

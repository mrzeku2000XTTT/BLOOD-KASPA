# Pinned Rusty Kaspa v2.3.0 GetBlocks mapping

This is a bounded historical adapter. All source references are paths in
the pinned original Rust source tree included in the development archive.

| Original source / function | Blood staged correspondence | Scope |
|---|---|---|
| `rpc/service/src/service.rs::get_blocks_call` | `range_op`, `qblocks`, `range_page` | Optional missing/empty low defaults to genesis, invalid transaction-without-block flags, inclusive low, exact merge-set budget, terminal coverage anticone and duplicate filtering, ordered list + optional corresponding blocks. |
| `rpc/core/src/error.rs::InvalidGetBlocksRequest` | `qblocks` typed error | Exact pinned invalid-flags error text. Unknown/out-of-scope archive hash returns explicitly archival official-format RPCError instead of current node claim. |
| `consensus/src/consensus/mod.rs::get_hashes_between` | `range_open`, `range_page` | Only validated original sealed local body-history scope, no arbitrary low/sink and no false status/retention. Inverse restricts prefix. |
| `consensus/src/processes/sync/mod.rs::antipast_hashes_between`, `find_highest_common_chain_block` | `range_page` | Find common selected chain ancestor using physical forward/reverse selected map, whole **unfiltered** merge-set length budget before filtering original low's inclusive DAG past; highest reached appended once. |
| `consensus/src/model/stores/ghostdag.rs::consensus_ordered_mergeset` | `range_open` | Selected parent first, remaining exact archived past difference ascending by blue work then raw hash. Cross-check native sealed source merge lists when supplied; independent source oracle matches all320 verified original context rows. |
| `consensus/src/processes/traversal_manager.rs::anticone/antipast_traversal` | `range_anticone` | Same BFS stop at inclusive sink past, exclude sink future and deduplicate visited, parent order from original headers. Input is explicit known archived prefix terminal tips sorted sink first then descending work/hash. |
| `consensus/src/consensus/mod.rs::get_anticone`, `pipeline/virtual_processor/processor.rs::pick_virtual_parents` | **Not current implementation** | Rust would read actual mutable current virtual parents (including candidate filtering, current validity, retention and possible random selection). This bounded archival adapter supplies explicit complete original prefix tip coverage instead; no claim current virtual parent API or adoption. |
| `rpc/grpc/core/proto/messages.proto` / `rpc.proto` GetBlocksRequestMessage/GetBlocksResponseMessage | Existing strict official envelope + `range_op/qblocks` | Exact official fields 1031/1032, ordered repeated block hashes / optional corresponding RpcBlock header & full non-verbose original transaction projections. |
| `rpc/grpc/core/src/convert/header.rs`, `rpc/grpc/core/src/convert/tx.rs` | Existing shared `qproject` and verified body decoder | All original consensus fields only. No invented verbose/current fields or status. |

The source archive profile has original mergeset_size_limit=64 via its
pinned config, hence original RPC budget 65. Actual response total can
be 67 due to the original loop/append/inclusive-low semantics and may
append bounded terminal anticone after reaching the selected tip.
This is not a new transport limit or a current network parameter choice.

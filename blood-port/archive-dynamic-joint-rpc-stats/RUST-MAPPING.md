# Rust v2.3.0 parity boundaries: archived query statistics

Pinned original Rust source included in reference tree. Production
ported code is Blood, official schema is only serialization/reference.

| Original source | Behavior in this bounded Blood archive node |
| --- | --- |
| `rpc/service/src/service.rs::get_sink_call` | Official field1012/1013 request/response; same conceptual selected tip as proved by the *archival* active scope6 forward/reverse selected-chain map, recomputed bounded tip rank, sealed original header. No current virtual sink assertion. |
| `rpc/service/src/service.rs::get_sink_blue_score_call` | Official field1054/1055; exact original blue score of that archived sink. Never returns row count or selected height as score. |
| `rpc/service/src/service.rs::get_block_count_call`, `consensus/src/consensus/mod.rs::estimate_block_count` | Original estimate uses virtual DAA score minus retention-root DAA score; header count is max(headers selected tip DAA, virtual DAA) minus retention-root DAA, saturating; optional missing header tip uses virtual score. Private numerical helper and five unit vectors, no authority. Actual current unavailable. Return official field1033/1034 typed error rather than substitute archive length or sink DAA for virtual score. |
| `rpc/service/src/service.rs::get_block_dag_info_call`, converter `get_difficulty_ratio` | Original response needs actual virtual bits/PMT/DAA/parents, processing pruning point and sink, exact network config and estimated counts. No full current or committed virtual context here: official field1035/1036 typed refusal. Do not substitute sink bits/timestamp/DAA/header pruning declaration, terminal coverage tips, or invented network name. |
| `rpc/service/src/service.rs::get_headers_call` | Pinned Rust explicitly NotImplemented, so archive route refuses rather than misstate support. |
| `rpc/grpc/core/proto/messages.proto`, `rpc.proto` | Exact official request/response envelope+fields, independent original schema encode/decode/roundtrip. |
| Original scope6 sealed archival History and physical selected-chain/UTXO joint store | Separately named custom archive_stats.proto, private generation-pinned ReadStats route, not official RPC or simulation of live node. Includes actual complete canonical header/body inventory scope, physical root/sequence/count, exact selected path/accepted IDs, immutable original coverage tips, explicit false current and virtual flags. |

The Rust current response depends on authoritative current runtime
virtual state and retention root, not the historical block header.
This module preserves the distinction. Arithmetic-only helper is a
future building block; actual archive GetBlockCount is refused even
when all321 original source rows are verified. Actual public TN10
predecessor and retained current proof still absent.

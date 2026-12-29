# Archival DAA score timestamp estimate

Blood 0.0.22 local service for official `GetDaaScoreTimestampEstimate`
(request field 1096, response field 1097) on
`/protowire.RPC/MessageStream`.

GetBlocks pagination is already implemented in
`blood-port/archive-dynamic-joint-rpc-range` (fields 1031/1032, private
generation route, native oracle). This package does not reimplement it.
Pinned Rust `get_headers_call` returns `NotImplemented`, and the archive
stats route already refuses that method. This package does not add another
refusal wrapper.

The served samples are the 16 mainnet pre-checkpoint
`(daa_score, timestamp)` points hardcoded in Rusty Kaspa v2.3.0
`2607c4629fe3eddad4e957247c6955358fc96e04`,
`consensus/src/consensus/mod.rs` `get_chain_block_samples`. Interpolation
follows `rpc/service/src/service.rs`
`get_daa_score_timestamp_estimate_call`: walk samples from newest to oldest,
interpolate with IEEE-754 `f64` between neighbors, and extrapolate past the
newest sample with `Params::target_time_per_block`. For pinned mainnet
`BlockrateParams::new::<10>()` that target is 100 milliseconds. There is no
selected-chain read, pruning store, or current virtual sink. A result above
DAA score 1312860 is that archived extrapolation, not a live network clock.

`current_adoption_allowed` and `live_sync_enabled` stay false. Requests with
more than 32 scores return `archival DAA sample query exceeds 32 scores`.
Empty scores return an empty timestamp list. Malformed protobuf is rejected.
Every other method, including GetBlocks, is unimplemented. The listener is
`127.0.0.1` with an ephemeral port, a 4 KiB request, and a 4 KiB response.
Rust is not linked.

```sh
python verify.py --emit
python verify.py --engine vm
python verify.py --engine native
```

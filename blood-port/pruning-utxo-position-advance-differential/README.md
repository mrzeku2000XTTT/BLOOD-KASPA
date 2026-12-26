# Actual pruning UTXO-set position advancement and root preflight

Pinned Rusty Kaspa v2.3.0 (2607c4629fe3eddad4e957247c6955358fc96e04), Blood0.0.22. Source-only original Custom450 archival skip-PoW evidence. Extends post-virtual-pruning-workflow-differential from selected diff identity/position marker planning to **actual complete root-bound typed UTXO diffs**; no physical DB, current adoption, runtime status, public peer, mining, signing, keys or funds.

## Genuine archived route and independent evidence

The exact public archive generator verifies 1,200 canonical original header identities and independently replays genesis through602 (603 roots, actual canonical body Merkle checks, 391 historical own public signature checks and 391 unique full witness verifications, 1,124 accepted source evaluations, zero declines). It retains just the **136 actual selected-path past-state snapshots** and produces 135 typed selected-edge differences. Earlier independent archived source receipts already verified the original header commitments; this package independently recomputes each captured full UTXO root from original body acceptance. The 206/402/602 canonical snapshot digests also match the previously verified original root-bound receipts. This is past state at the declared pruning position, not a virtual post-state.

| Point | UTXOs | Actual header MuHash root |
|---|---:|---|
|206|198|1daf1e647c567efc8946989647ec121efa636710ab7bb94feba62efe844f35a1|
|402|587|672fac955e1ac029431f0d954dc9afc2d16b0e1772f965ae567d619b386688fe|
|602|987|f975b3bf10b3768557b7e66fc5a8e3ec04d275346672cdd3e45d5247806d3085|

Actual selected path 206→402:69 links; 402→602:66 links. Across all135:1,179 additions,390 removals,1,704 exact modeled physical operations (includes135 position writes). Each physical image uses current UTXO key trim and current value layout with zero covenant and the original store prefixes 11 (pruning UTXO),12 (position),60 (sync flag). Stable flag true is an explicit modeled starting state and remains unchanged; not an observed database flag. The independent Python generator encodes physical keys/values and marker hash. All canonical rows, input/diff and physical digest pins are in FIXTURES.json. Two independent regenerations produced identical headers.bin, advance.bin (198,559 bytes) and original reference input. Those binaries are scratch only and not committed.

## Compiled-original reference

Original pruning_processor/processor.rs::advance_pruning_utxoset, confirm_pruning_depth_below_virtual and assert_utxo_commitment are extracted verbatim, along with original DbUtxoSetStore.write_diff_batch and iterator, original UtxoKey trim/parse/conversion, PruningMetaStores.utxoset_position/set_utxoset_position, CachedDbAccess.write_many/delete_many/build_write_key/delete_both_layouts, CachedDbItem.write, BatchDbWriter and underlying original public UTXO preimage, MuHash/U3072 inserted-only arithmetic. All original source hashes and exact staged source hashes are recorded. The original final sanity checks recompute full actual original UTXO sets using original inserted-only MuHash; each successful original modeled DB step also independently reconstructs full root in the test adapter. No claim of compiled general original inverse or complete original node.

Adapters use explicit in-memory byte maps, fully populated modeled caches, canonical selected path and typed diff store, semantic lock/flags and deterministic atomic batch recorder. UTXO value serialization uses the independently verified current layout, not an actual external serde/bincode evaluation. The modeled DB requires exactly delete-before-add and final position in the same batch. It verifies full physical key/value map, exact canonical typed state digest and original MuHash root for every successful step. Two fresh compiled-original executions agree byte-for-byte: result SHA256 4a22ce7e6458225a7f704f3a8407cdf4f375cdbdbb71ed4447fb7a4294c978db, 135-row result trace SHA256 7ad0a2b7e15a8f7f543755e4294f4483335108eb6c0401176e6ad81bc45101b8, which is also independently reproduced in Blood.

The original processor assumes trusted UTXO diffs exist and root sanity is optional and terminal. Explicit test controls demonstrate:

- Five injected atomic model DB failures **before** write at route indexes0,2,69,72,134. Physical image and persisted position remain actual rows206,213,402,413,599 respectively; original caches already contain attempted211,215,407,414,602 respectively. Original unwrap panics; no claim that an actual node serves stale cache or resumes after panic. Reconstruct cold from exact physical rows, not cached marker, and resume remaining135,133,66,63,1 selected steps, respectively.
- Consensus-exit/transitional-IBD checks stop before the next step with exact persisted and cached row407; fresh model resumes to602. Insufficient virtual depth and missing required diff refuse before any write.
- Deliberately corrupt an amount in the otherwise actual final trusted addition into row402. Original low-level model commits the changed UTXO bytes and position402 **before** its exact terminal MuHash sanity assertion panics. This is an explicit corruption control, not an accepted real archival transition. It demonstrates why untrusted or missing diff context cannot be used as accepted state.

## Native Blood immutable preflight and recovery

kaspa.archive_relative_anchor.open_position_corpus binds exact original independently pinned canonical source + full diff corpus, parses sorted typed records and selected predecessor relationships, and recomputes the complete initial 206 MuHash and physical image. No raw receipt token from hash alone. position_route checks actual source sink and ordered next_points, derives exact selected-chain links, and refuses missing/wrong edge or candidate ID. kaspa.scalable_proof.link_position_route consumes the previous **opaque** PruningMovePlan, recomputes the independent 1,200-header route, compares exact point roster, selected chain and sink identity; prior full 3,056-header plan for sink855 produces 206→402, and sink1052 produces 402→602 and the coalesced 206→602 route.

For each prepare_position_step, the exact full old removed records must exist, new keys must not collide, the original selected parent/supplied state identity must match, the real new MuHash root must match the actual canonical header, and full resulting typed state/physical digest must match the independent source fixture. Blood's previously verified native MuHash add/remove/update is normalized every step; the plan is issued only **after** root preflight. review_position_step compares entire old sealed source/corpus/row/id/root/state/count/physical identity; stale plans or modeled precommit interruption refuse. position_image/restore_position reconstruct the complete canonical typed rows and reverify MuHash and exact previously pinned marker/physical image; merely rehashing a caller-provided image or presenting a marker does not confer authority. Actual interruption/reopen at all five before-write positions and p402, altered typed removal/addition and corrupted cold image, stale plan, wrong route and re-pinned altered corpus are checked. The native test checks every edge's independently pinned physical/typed root trace against the compiled-Rust output. Its previous independently replayed archive body/signature evidence is source-bound; this module is not a new arbitrary transaction/body validator or database.

The route, corpus, current snapshot and step plan are sealed; current_position_write always refuses. The native_checks.blood helper is staged only in test mode and returns bool, not an authority. Native Blood **1/1** full actual integration test; VM **1/1** parser/limit control; check/lint0; **4 external compile refusals** for private plan, rows, corpus identity and internal pin. Fresh stage source bytes identical to the actual 37-file native stage. No full state or runtime authority is minted from a workflow receipt. Actual durable crash testing, synchronization and physical pruning remain separate.

## Reproduction

Pinned earlier verified rustc1.85.1/LLVM19, libsodium.so.23 (public hashing only), libcrypto.so.3 (SHA256), Blood0.0.22/Clang19. Existing original canonical archive and pinned prior source-only modules are reused. No opaque fixture blobs committed.

    python3 fixture.py --stage /tmp/pruning-position-input
    python3 run_reference.py --stage /tmp/pruning-position-rust --fixture /tmp/pruning-position-input --rustc /path/to/rustc
    BLOOD=/path/to/blood python3 run_blood.py --engine native --fixture /tmp/pruning-position-input
    BLOOD=/path/to/blood python3 run_blood.py --engine vm
    BLOOD=/path/to/blood python3 run_blood.py --engine privacy

Original sources:
- [Pruning processor](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/pruning_processor/processor.rs)
- [Pruning metadata store](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/model/stores/pruning_meta.rs)
- [UTXO-set store](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/model/stores/utxo_set.rs)
- [Original consensus MuHash preimage](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/muhash.rs)

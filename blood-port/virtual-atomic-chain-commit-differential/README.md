# Actual archived virtual candidate → atomic selected-chain / UTXO commit prerequisites

Pinned Rusty Kaspa v2.3.0 (2607c4629fe3eddad4e957247c6955358fc96e04), Blood 0.0.22. Source-only original Custom450 skip-PoW archive; read-only Blood-native plan, in-memory original Rust store differential. No real DB, historical/current status issue, live network, mining, signing, or funds.

## Source-bound candidates

Reuse the exact seven actual independently replayed, native root-bound selected-past anchors and edge authority from archive-utxo-relative-anchor (602,603,604,651,655,656,657). From the actual rooted states plus each selected tip's complete original signed body, independently verify original header/body Merkle/IDs, original own public signatures, maturity, value and storage-mass predicates, and apply its coinbase and own ordinary at the singleton virtual DAA. Fresh original compiled cold sampled window methods run across 662 original source header/GHOSTDAG rows for five singleton tip contexts; an independent numeric oracle verifies actual samples. Old parent lanes stem from the previously verified actual p602 snapshot. Reconstruct sequence-only state across 21 selected-chain original headers, using the prior independently verified all-accepted original merge rosters, and compare every reconstructed sequence to its original header. No second UTXO archive replay needed for the current test. The fixture regenerates all source evidence independently and can regenerate the prior seven anchors if absent.

| Selected tip | Actual rooted past rows | Sole-parent virtual rows | Virtual case |
|---|---:|---:|---|
|602|987|992|Genuine archived child603/604 root/seq match|
|603|992|994|Hypothetical sole-parent virtual; original own body and verified rooted inputs|
|604|992|994|Hypothetical sole-parent virtual; different original own body|
|656|1089|1092|Hypothetical sole-parent virtual; actual storage-mass23 transaction|
|657|1096|1102|Genuine archived child660/661 root/seq match|

Actual 603 and604 have identical past-state root/sequence; **their virtual root and sequence do not match**: 603 virtual root 982b0d4f… vs604 ad471ad4… and sequences c1ed7cb6… vs da085a9f…. Active virtual identities must never be deduplicated using equal past state. This real selected sibling reorg requires virtual 3 additions and 3 removals, even though the past-state aggregate diff is empty. The actual 656→657 selected reorg splits at651 (reverse656 then forward655,657). Its singleton virtual state changes by 9 removes and19 adds. All five candidates, own diffs, actual input pins, numeric/sequence context and outputs are in FIXTURES.json. The 603/604/656 virtual scenarios are explicitly hypothetical; no claim of historically observed active virtual state.

## Compiled original selected-path/store differential

Original traversal_manager.rs::calculate_chain_path, processor.rs::commit_virtual_state, selected_chain.rs::DbSelectedChainStore.apply_changes plus readers, utxo_set.rs::DbUtxoSetStore.write_diff_batch, original UtxoKey and U64Key conversion, DbVirtualStateStore.set_batch, CachedDbAccess write/write_many/delete/delete_many/build_write_key/delete_both_layouts, CachedDbItem.write and original BatchDbWriter methods execute in the original Rust reference. Exact actual source paths and hashes in RUST-SOURCE-PINS.json. The source registry is checked: forward index20, reverse index21, highest22, virtual UTXO27, post-Toccata versioned virtual state key [28,1].

One original WriteBatch per route records UTXO deletes/adds, virtual state, chain forward/reverse changes and highest index. Seven routes: 602→603, 603→604, 604→603, 603→602, 656→657, 657→656, 602→602. 114 total modeled batch operations, including no-op same sink still writes virtual state and highest marker. Original exact physical UTXO key (trimmed LE index) and value fields (current bincode zero covenant), forward/reverse/marker bytes compared against independent Python exact map digest. The retained selected-chain floor602 is index0, not genesis, and actual paths preserve both forward/reverse identities.

Adapters use complete byte maps, fully populated modeled caches, selected ancestry, local OpenSSL SHA256, in-memory lock/LKG and deterministic WriteBatch commit/fail recorder. No RocksDB, real concurrency, original serde/bincode or real crash recovery. The full virtual-state value is an explicitly labeled semantic projection containing selected tip, daa/bits/pmt/blue, exact MuHash root, one-element sequence commitment representation and state digest, **not claimed full original bincode**. Only virtual-state key/version, ordering and checked semantic fields are modeled. Physical map digests exclude full virtual-state value (key28,1) rather than pretend its encoding was ported.

**Failure distinction:** all seven injected final DB write failures abort via the original unwrap panic. The modeled DB image remains old but original cache updates and LKG virtual state have already happened (for same sink they are equal). Real production code panics; no claim that it serves wrong data after panic or that real DB can be safely resumed without recovery. The old physical state has not been switched in the model. The original low-level selected chain writer trusts its caller's path; a synthetic wrong non-tip removal at retained base602, followed by adding604, writes a missing index0 and stale reverse603 without validating the suffix. This is intentionally tested as original lower-level permissiveness, not an accepted real route.

## Native Blood immutable plan

Source-fixed virtual candidate descriptors derive from exact body and past-state oracle and the previous opaque Anchor; no caller-selected roots. kaspa.archive_relative_anchor.seal_virtual independently applies source-verified own typed add/remove sides to the entire sealed rooted prior state, checks digest/row count/MuHash, rehashes parent lanes and sequence metadata against source-fixed actual parent sequence, checks original selected shortcut ancestry, and computes new KIP21 lane activity/root/context/payload and sequence from actual fixed body identities. Signature/mass qualification and numeric window membership for the five descriptors are independently verified by the existing original source fixture; this package is not a new general transaction validator or full sampled window graph implementation.

prepare_commit consumes both immutable VirtualCandidate objects and the existing opaque Resolved selected-past path. It derives full source chain rooted at602, exact common/suffix and forward/reverse order, matches the relative resolver's endpoint/sides, reverses old virtual diff, applies exact selected-past relative aggregate, then applies new virtual diff. Every intermediate state identity/root matches the corresponding actual anchor. The direct net difference independently rechecks final MuHash. Physical UTXO and selected map byte digests before/after match original semantic store and independent Python; full virtual-state metadata verified separately. Only private CommitPlan contains next candidate; review_commit compares old source/ID/row/root/state/sequence/count before returning a new immutable read-only candidate. Wrong equal-past sibling, stale old and blocked missing-reverse resolution cannot produce an active result. current_commit always refuses; no physical writer/current authority.

This supplies prerequisites for a safe future persistent design: authenticate full previous-state identity and exact selected chain, derive immutable candidate UTXO/sequence/path, stage all bytes, atomically publish one authoritative generation pointer **before** exposing replacement caches/read view. Never infer pointer success from cache update, and never accept arbitrary path mutations. Actual physical storage/crash testing is separate in Storage's existing joint-pointer work; this package does not duplicate it.

## Reproduce

Use pinned rustc1.85.1 and local libcrypto.so.3; existing Blood0.0.22/LLVM19 toolchain. Original source and prior package ledgers checked. Optional --anchors uses previously regenerated and independently pinned root snapshots; omit it to regenerate prior actual anchors in scratch.

    python3 run_reference.py --stage /tmp/virtual-atomic --rustc /path/to/rustc [--anchors /path/to/prior/exact/anchors]
    BLOOD=/path/to/blood python3 run_blood.py --stage /tmp/virtual-atomic/commit --engine native
    BLOOD=/path/to/blood python3 run_blood.py --stage /tmp/virtual-atomic/commit --engine vm
    BLOOD=/path/to/blood python3 run_blood.py --stage /tmp/virtual-atomic/commit --engine privacy

No opaque data or binary fixtures committed. All actual rows/captures generated/opened from prior exact public archival source in scratch. Final verification transcripts are compact source-linked receipts.

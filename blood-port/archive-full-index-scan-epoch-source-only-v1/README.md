# Historical FullIndex wallet scan, epoch and V2 wire — additive source candidate

**SOURCE-ONLY PUBLIC DRAFT. All newly composed Blood compiler/VM/native tests UNRUN.** No live node/wallet RPC endpoint, current balance, transaction creation, signing, wallet credentials, funds, public network, accepted-chain authority or custody. The original current-index refusal remains unchanged. This is one coherent additive source layer for the existing native archive index rather than four independent runtime owners.

## What it adds

- Existing receipt-qualified immutable full historical Devnet Custom450 index (not mainnet/current TN10) remains the sole source. Reuse existing canonical 64-shard full state binding and existing ordered address page, with the exact SDK display maturity parameters and independent original addition-formula test oracle. Stasis is a separate diagnostic, not spendable balance.
- One selected bounded page passes through the existing native scan lifecycle reducer, 32 ordered watches and up to 128 rows. First scan registers exact watches and inserts only vacant rows, classifies and groups pending/mature discoveries, tracks stasis without false discovery, and matches every selected record and display class. Same immutable page repeated must have zero inserts or new discoveries. Complete-full-watch only for single genuine full-range no-input/no-next page with exact total display equality. An ending continuation page is never a complete global scan.
- Opaque local continuation binds exact captured immutable content epoch: row/root/block/DAA/count/source/sequence/state digest/generation/revision/open mode, ordered watch list, inclusive range, expected first-unreturned coordinate. Same historical row5000 root and legacy portable cursor at rev3 vs rev7 must refuse cross-epoch continuation. Existing portable raw read-only page API remains unchanged. The new typed RPC fields come from the single selected actual Page (not recomputed from balances), exact optional address/outpoint/amount/script/DAA/coinbase/covenant and cursor. Identical independent opened immutable content epochs may compare equal; this is NOT a physical path lease, instance identity or active pointer freshness.
- Optional wire layer provides explicit local-only original protobuf method 1120/1121 envelope on an existing opaque FullIndex session with exact owner-held continuation, 4096 byte request bound and 65536 complete outer reply cap. No success prefix or stale/raw replay cursor. Original field shape only, stricter than upstream's general arbitrary cursor/default limit behavior. No current service registration or new external dispatcher/listener. No stock/protoc runtime parity claimed by static byte projection. Optional wire source/test literals regenerated from exact public fixture manifest, rather than shipping a duplicate raw vector dump.

## Inputs and reproducibility

All inputs are explicitly supplied local source checkouts, never auto-downloaded or executed. Pinned original source references:
- Public node repository mrzeku2000XTTT/BLOOD-KASPA, direct checked reference f206969953c17259cda9d4d3a3b03eda8b38ff08 and earlier exact source epochs in SOURCE-PINS.json. 21 relevant repository-relative source files +19 exact original Rust reference files verified by SHA256 and Git blob. Optional sanitized wire layer separately verifies 7 node /8 Rust pins (overlapping sources).
- Original Rusty Kaspa 2607c4629fe3eddad4e957247c6955358fc96e04.
- Exact existing canonical FullIndex source stage from the published blood-port/archive-full-address-index prior staging (126 pure /130 native files). No binaries, database snapshots, raw private wallet material or additional transaction/source records are shipped. The immutable original public fixture manifest and original source stage supplied by caller already contain public historical vectors. Cursor literal tests generated in memory from the exact prior public manifest.

For **source-only verification**, Python 3 standard library (no third-party tools). Use explicit existing canonical source directories:

    python3 -B -E verify_source.py --node-source PATH_TO_PUBLIC_NODE_CHECKOUT --rust-source PATH_TO_PINNED_ORIGINAL_RUST_CHECKOUT

This reads only listed canonical sources and exact repository-relative pins, derives the small canonical workspace/package transformation, reuses exact existing reducer/maturity extraction, reconstructs the original native test source from three literal prior-stage transforms without running that stage script, checks every original query assertion byte-for-byte after removing only reviewed new source calls, and regenerates expected cursor coordinates. It validates the complete candidate ledgers against known original base ledger and reviewed exact overlays. The verifier does not claim to have inspected a caller's actual base-stage files or run any original/natively compiled code.

For **optional exact source-only stage inspection** (not test execution), supply a previously independently qualified pristine canonical base stage directory, with no cache, binaries or extra files. This package never creates/fetches that prerequisite:

    python3 -B -E stage.py --node-source PATH_TO_PUBLIC_NODE_CHECKOUT --rust-source PATH_TO_PINNED_ORIGINAL_RUST_CHECKOUT --base-stage EXACT_CANONICAL_SOURCE_ONLY_BASE --mode VM --layer epoch

Default verifies complete bytes in memory, does not write. If a source-only output is explicitly desired, supply --output NEW_DEDICATED_SOURCE_PATH outside all source roots; the path must not exist, all source files must be regular and exact; no overwrite/deletion/retry. Output contains only the exact composed stage source, not compiler cache/runtime or user data. Preserve the canonical input unchanged. To inspect exact native source variant set --mode NATIVE. To include optional explicit archival V2 wire layer use --layer rpc-v2 (same source-only gate). No network, mount, shell, compiler, executable or original test runs are initiated. A missing pin, path or capability prerequisite fails closed. This is not a way around a denied runtime isolation preflight, and no instructions here grant one.

Stage hashes (full exact path ledgers under ledgers/ and rpc-v2/):
| scope | pure files | native files |
|---|---:|---:|
| canonical prior |126|130|
| scan+epoch |139|145|
| optional archival V2 wire |142|150|

All prior canonical package/baseline files unchanged. Epoch adds exact display+scan+epoch files, capability-free canonical maturity/reducer dependencies, two native test-only replacement files (same previous checks preserved), independent epoch and page oracle test-only helpers. Only two original manifest changes (workspace member and dependencies), no new Fs/Net/Stdio caps or entrypoint. Wire successor adds exact three pure files, two additive native helpers and exactly two extra native test call sites; no cap or manifest change. The one coherent package is additive; does not overwrite existing canonical repo, and stage builder writes only brand-new source directories when expressly requested.

## Cross-owner planner boundary

Prior rooted historical planner remains separate. Source49 compatibility plan under compatibility/ inventories exact four shared-name package conflicts and three differently-named namespace aliases, 85-package prospective source map/262 files and 8 exact manifest rewrites, zero unresolved direct dependencies/cycles/matched lexical symbol conflicts. This is a descriptive future-resolution plan, NOT a merged stage/typecheck. No builder in this packet can materialize that hypothetical union. Existing full vs legacy stored marker has no owner/source tag, legacy rooted input discards observed Active generation, same root not a proof of stored-generation identity. No Eligible, Bound/FullState generation, funding or plan authority arrives from raw rows, SDK maturity, cursor or RPC. Explicit planner gate DistinctRootedOwnerRequired and planner_authority:false remains. Future join requires exact independent owner rebind and matching actual read-only archive epoch; verified stricter original planner checks not replaced. Optional covenant typed field test is proposal only, not part of these ledgers.

## Future acceptance — all NEW runtime unrun

See ACCEPTANCE.md. Existing older address index proofs and private rooted planner verified milestones retain their exact separate old receipts. New integration is static source reviewed only, not a current network sync milestone. Prior runtime isolation refusal remains unresolved, no alternative route in this packet. Any compiler/VM/native/actual source archive runs must be separately genuinely qualified/approved and independently supervised with exact source/tool/resource/path/cleanup evidence, otherwise stop. No actual signing, keys, funds, current balance authority, live network or new RPC writes even if test succeeds.

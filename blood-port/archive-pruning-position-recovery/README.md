# Durable archive-only pruning position import/recovery evidence

Pinned Rusty Kaspa v2.3.0 (2607c4629fe3eddad4e957247c6955358fc96e04) and Blood0.0.22. This separate module joins the previous root-bound actual archival pruning UTXO-position differential to an immutable **archival evidence** recovery store. It never operates on a consensus database, current peer, real active pruning point/virtual state, mainnet wallet, or physical pruning/GC. No delete operation is exposed. All actual raw fixtures are regenerated locally from the independently pinned original public Custom450 skip-PoW archive. No opaque capture or executable shipped.

## Exact source and state authority

The original compiled pruning processor and storage differential (post-virtual-pruning-workflow-differential plus pruning-utxo-position-advance-differential) established the exact order: history + point/index (+ retention root) metadata batch first; then each selected-chain UTXO diff + new position in one batch; optional terminal full-root sanity; retention/deletion callback only afterwards. The previous exact 135 native rooted positions 206→402→602 match the canonical 135-step original Rust/Python row/state/physical-root trace 7ad0a2b7e15a8f7f543755e4294f4483335108eb6c0401176e6ad81bc45101b8. Previous original Rust execution and native source are pinned, not recompiled again for this package. Real original 198→587→987 typed accepted-past UTXOs, 69+66 selected links, 1,179 additions and390 removals. No historical database status or actual accepted live ordinary pruning proof.

bind_pruning_recovery consumes the prior opaque PruningWorkflow (3,056 exact actual header graph), Context (1,200 exact canonical header roots/identities) and PositionCorpus (root-reverified initial206 + exact independently pinned complete selected diff bytes). It derives actual PruningMovePlan and PositionRoute from original sink855→point402, sink1052→point602 and verifies matching point roster, sink ID and complete selected links. The source manifest KBPRSRC1 includes workflow/context/corpus pins, initial canonical point ID/root/full typed state/physical digest/count, explicit archive or pending retention policy and complete independently derived ordered routes. In archival scope initial point206, UTXO position206, retention root/checkpoint0; source binding 6e9ea4ca41d4eae47d1b56e51f06c97fb6fa11bbbab68199953aacf4c62d928c. In nonarchival diagnostic retention starts206 and advances to402 with checkpoint206; binding 68126e9d6c917b7ab70fdf3a9f4986805802d864d03a3b96d444e54cce6d0d9b.

Neither marker checksums nor caller booleans mint current state. Historical position images are verified against exact pinned canonical header/root/ID/count and independently verified full typed-state bytes digest. Active cold restoration additionally **recomputes the full native MuHash root and exact physical row/position encoding** via previous restore_position. In-progress transition plans apply the prior root-preflight complete old/new typed diff, never arbitrary caller-delivered unknown rows.

## Immutable content publication and recovery

Each private single-writer evidence prefix has one exact source manifest, content-addressed immutable KBPPRM01 manifests and canonical KBPPRST1 rooted position images, and one 72-byte active KBPPRP01 pointer. Every manifest includes source binding, revision, exact prior marker hash, phase, source-derived point/position/retention/checkpoint/sink identities, full root/state/physical/count, position-image digest/length and ordered pruning history, plus checksum. The source/phase/coordinates are rederived, not trusted from persisted flags. The complete archival schedule has **138 exact manifests, 136 distinct position images, one source and one pointer (276 canonical files)**. Metadata-only transitions reuse the exact prior position image. No active consensus state serializer or real prefix11 database is fabricated.

| Revision | Actual point | Verified UTXO position | Recovery status |
|---:|---:|---:|---|
|0|206|206|caught up|
|1|402|206|position pending, same immutable image as0|
|2|402|211|position pending|
|3|402|213|position pending|
|70|402|402|caught up, full root587 UTXOs|
|71|602|402|position pending, same immutable image as70|
|72|602|407|position pending|
|137|602|602|caught up, full root987 UTXOs|

Archived final manifest pin 534f55c24ce349417556caf92a72bd0cff184670f41f54bb095d7c2639a8b41a; final canonical position image 93e6d44646f0b0e43f233c5a1af10377125eab45af83367d4f8818447fcbaafb. The independent Python oracle parses the actual prior source corpus, reconstructs all 136 complete position images from exact diffs and encodes all markers/source manifests/expected pointer hashes separately from Blood; ORACLE.json stores hashes and coordinates only. Two independent prior fixture regenerations produce identical oracle.

Before each next publication, verify source manifest and every required old immutable manifest/position object in the exact predecessor lineage, validate monotonic revision and metadata-only image reuse, refuse missing/divergent bytes, then durably stage the new objects, reread them, and verify the old active pointer has not moved. Advance the existing stable filesystem primitive only after exact old/new verification; a pending stage leaves the old marker and old rooted image selected. Reopen requires an independent expected active generation digest, exact manifest/source chain and full active-state restoration. Exact rollback of the pointer to an old genuine digest cannot satisfy an independently expected newer digest. If the caller supplies an old genuine expected digest, this API does not claim to discover external freshness. Missing pointer with surviving staged source/base files refuses rather than guessing. Scope is isolated private single writer, not real RocksDB, concurrent multiwriter protection or physical power-loss guarantees.

A stale prior plan cannot advance the active pointer. The nonarchival diagnostic executes all69 actual first-leg typed differences, matches all71 independent manifest pins and reaches point402/position402 with retention root402 **but checkpoint206**; the next plan returns PendingRetention. In archival mode retention remains0 and full progression to602 is permitted only as archival evidence. Even caught-up archive review and exact pending orphan evidence always refuse physical pruning/discard/current authority. No function advances a retention checkpoint by asserting unperformed data deletion.

## Native verification

Native Blood **2/2**: pure pointer control and actual 138-stage isolated stable file store progression, all independently expected source/marker/image hashes. Each stage rechecks required prior objects. Six pre-publication stages/cold reopens, exact root positions, stale plan stage/commit unchanged, old marker rollback, correctly checksummed point/position forgery, corrupt historical required marker/source, wrong source policy and pointer-absent orphan refusal. Original initial image/manifest stay byte-identical after final completion. Separately pure nonarchival 71-stage rooted diagnostic remains blocked on retention.

An independent native release CLI process harness exercises the most crucial recovery boundaries without repeating the entire 135-step disk run. **12 distinct fresh process cases, 6 positive, 3 refused unchanged, 3 actual SIGKILLs**. Kill after stable point-metadata objects before selection: revision0 point206/position206 remains selected; cold restart refuses orphan revision1, then exact reissue chooses revision1 point402/position206. Kill after stable first selected-diff objects before selection: revision1 remains point402/position206; cold reissue selects revision2 position211. Kill after next position pointer was stably published: fresh process reauthenticates revision3 point402/position213 with nine exact files; stale revision2 request refuses unchanged. Every selected/pending file name and content digest matches independent oracle. These are actual controlled process interruptions after documented stable API boundaries, not abrupt power-loss or in-progress pointer write claims.

VM **1/1**, check/lint0 for core and release app, **4 external compile refusal tests** for private source, state marker, plan candidate and private pointer helper. Exact regenerated native 40-file and CLI 41-file staged source manifests. PROCESS-VERIFICATION.json records actual native process outcomes and binary digest (not a shipped binary); VERIFICATION.json records the overall source-only scope.

## Reproduce

Use prior verified Blood0.0.22 and Clang/LLVM19. First regenerate exact old root-bound corpus using prior pruning-utxo-position-advance-differential/fixture.py; supply scratch fixture directory. No actual network or other database paths.

    python3 ../pruning-utxo-position-advance-differential/fixture.py --stage /tmp/pruning-position-input
    python3 oracle.py --fixture /tmp/pruning-position-input
    BLOOD=/path/to/blood python3 run_blood.py --engine native --fixture /tmp/pruning-position-input
    BLOOD=/path/to/blood python3 run_blood.py --engine cli --fixture /tmp/pruning-position-input
    BLOOD=/path/to/blood python3 run_blood.py --engine vm
    BLOOD=/path/to/blood python3 run_blood.py --engine privacy

Original primary source boundaries:
- [Pruning processor](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/pruning_processor/processor.rs)
- [Pruning metadata store](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/model/stores/pruning_meta.rs)
- [Pruning UTXO-set store](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/model/stores/utxo_set.rs)

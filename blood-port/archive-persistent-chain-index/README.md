# Native paged archive chain index + reorg journal (Custom450)

V0.10. Actual original public **Custom450 Devnet archive, skip-PoW=true**.
Pinned Rusty Kaspa v2.3.0 commit
2607c4629fe3eddad4e957247c6955358fc96e04, Blood 0.0.22. Uses the actual
existing sealed integrated archive proof through row221, including
historical signature/accepted outputs, GHOSTDAG, sampled DAA/PMT, actual
rewards, sequence and MuHash. This is not network admission, live node,
mainnet/testnet acceptance, mining, key generation, transaction signing
or broadcast, or a real DB import. No synthetic replacement of archive.

## Pinned reference and scope

- Original testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz
  SHA-256 b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970.
  Earlier archive-ordinary-replay-extended and exact archive-context-windows
  prove original immutable row1..221 source identity, body Merkle, actual
  historical accepted-past commitments and actual selected parents. They
  use pinned custom 1 BPS K20, difficulty32/sample2/min16, PMT27/sample10,
  coinbase maturity200, pruning450, storage parameter10000, skip-PoW=true.
  These fixed proofs are not network-valid PoW.
- consensus/src/processes/traversal_manager.rs::calculate_chain_path:
  common ancestor, removed path backwards, added path forwards.
  consensus/src/pipeline/virtual_processor/utxo_validation.rs:
  accepted past rather than current-body outputs, and processor.rs:
  relative UTXO state. This offline projection explicitly chooses a known
  archived checkpoint; does not implement virtual sink election,
  finality/pruning or live block processing.
- Prior storage-codec and storage-value provide exact compressed outpoint
  key and canonical current UTXO DB-value bytes. Prior
  storage-revision-replay and journal-state-replay provide bounded
  complete state witness and atomic WAL image transition.
  Local catalogue and active journal are not Rust RocksDB formats.

## Paged immutable archive catalogue

1. verify(seed, source) requires entire exact 221-row archive and actual
   opaque proof from kaspa.archive_ordinary_extended.replay. Actual
   archive_context.reconstruct derives full selected-parent roster.
   All original row1..221 IDs, canonical header/body content digests,
   body Merkle/UTXO/sequence roots, DAA/blue/work and selected parent
   indexes are indexed; row0 is verified original genesis ID sentinel.
   Actual complete accepted-past states 211..221 are extracted from
   sealed integrated proof; independently recompute full MuHash against
   each original declared root. Earlier rows have verified header
   commitments but not local materialized output versions in this
   catalogue. No arbitrary rows/truth booleans accepted by API.
2. KBAIDX01 v1 immutable file: magic/version, genesis, original archive
   SHA-256, digest of exact original source ID/header/body bytes,
   block count and checkpoint span; explicit numbered SHA-256-bound
   pages and trailing entire-catalogue SHA-256. Three groups of 32-item
   pages: ordinal block records (242 bytes per record); secondary
   lexicographically sorted 32-byte ID+u32 row records; exact accepted
   output versions (compressed outpoint key, current bincode value,
   11-bit membership mask). Same outpoint with distinct accepted DAA
   across actual branches is a distinct value version. Identical
   value versions shared across checkpoints, not copied 11 full tables.
   Every materialized row looked up and matched against actual proof row.
3. Ordinal query indexes immediately to its 32-item page; hash query
   binary searches fixed-width reverse table; checkpoint outpoint lookup
   binary searches output page boundaries then scans relevant pages,
   reconstructing exact UTXO value with original canonical codec.
   Chain lookup walks selected parent records to genesis; reorg returns
   actual common ancestor, ordered removed and added paths; full path
   digest uses original 32-byte IDs. All branch records remain
   addressable while any checkpoint is active.
4. Publish/reopen immutable catalogue via actual bounded no-follow
   stable durable write, exact verified replay equality, page SHA-256
   and overall SHA-256; existing identical bytes idempotent, foreign/
   corrupt existing file refuses. Opaque Verified constructed only via
   actual archive proof, not caller-authenticated digest. Reopen from
   process restart requires fresh reconstructed actual archive proof
   (native test exercises this); persisted index is not self-authenticating.
   Full original raw blocks remain in pinned archive/fixture source;
   catalogue stores canonical hashed identity and source references,
   not another duplicate full archival body store.

## Journaled active UTXO + selected-chain marker

The whole selected chain is not duplicated into limited active UTXO
image. Active marker KBAMRK01 binds immutable catalogue digest, actual
tip row, full genesis-to-tip path commitment, exact original block
hash/UTXO root/sequence root and row count; prior physical selected-chain
forward/reverse keys contain only active tip at actual archive-relative
selected-chain height. Other selected path positions are obtained from
verified catalogue. Local metadata, not full Rust selected-chain store.

initialize requires an already durable exact catalogue, verified
checkpoint row (211..221), distinct new checkpoint and WAL paths.
Creates actual prior journal initial pair with exact physical UTXO rows
and marker. Two-file initialization itself is not atomic: missing pair
or foreign file refuses; no automatic repair. Private stable-directory/
serialized single-writer contract.

plan takes explicit verified old/new checkpoint and expected local
revision. Reconstructs exact before image from sealed original records
and canonical metadata at requested revision; computes direct complete
row difference including value-version changes; actual MuHash apply
and revert, full independently rebuilt target state and root, exact
destination image and prior journal plan. Relative move can cross
common ancestor below materialized state span: exact endpoint state
difference and original ordered chain path, **not** per-intervening
block transaction replay of unavailable state snapshots. Same-root
siblings still change selected-tip marker, path and revision. Actual
prior journal appends complete UTXO+marker batch, verifies exact
before/after and exact revision; stale plans/torn or foreign tails
refuse. Reopen validates current marker/catalogue linkage, full logical
physical witness and MuHash from sealed proof. reopen is diagnostic
(may return last complete state with clean=false); reopen_active only
returns clean state. No automatic discard or activation of incomplete
tail. checkpoint uses actual prior stable checkpoint and WAL rotation
after exact verified after-image. No live DB or actual virtual selection.

Scalability boundary: fixed-size index pages and deduped output versions
remove replicated chain-path rows and repeated full checkpoint copies
from persistent active image. Binary searches on page tables are
bounded; build sorts small finite arrays and retains actual sealed
proof and 11 state rows in memory. Outer index read is bounded whole-file
read (2MiB ceiling, 128 pages, 4,096 version entries) rather than
streaming disk B-tree/mmap or production cache. Active UTXO journal
retains existing 256-row physical snapshot cap; observed 224 UTXOs +
4 marker/index rows fit. Later known row320 has 422 UTXOs and needs
independently designed sharded/general transactional storage; do not
call this implementation compatible with it or production scale. Real
signatures verified only by inherited archival module; no key generation,
signing or network.

## Independent results and reproducibility

generate.py reads actual original gzip SHA and independently produced
prior archive/transaction source receipts, constructs exact catalogue
bytes, output masks, actual paths and exact physical active image SHA
at each revision independently in Python. Oracle has 22 pages (7 block,
7 reverse, 8 accepted output), 221 blocks, **253 distinct accepted
output versions vs 2,341 state membership occurrences** across eleven
actual snapshots, 88,299-byte index. Catalogue SHA
d174380b26d442de396784a73df76ac49ced3baf733615411ceb6ea920e8baa9.
Original accepted signed ordinary input present in row212, absent in
actual accepting child214; real same outpoint two value versions at
row216 vs219.

Expected real transitions [211,212,214,216,217,219,220,221,214]:
- 211→212 common203, actual remove [211,206], add [205,209,212].
- 216→217 equal-root siblings, common214, one removed/added.
- 217→219 diverges back to203; 219→220 equal-root siblings.
- 220→221 actual five-source merge, 224-row root
  c07c545a01c78102e6c900942990972f47868b17b09d91407871f6b32d16df59.
- 221→214 common203; removes six and adds four actual selected path
  entries. Actual native journal root and complete physical images
  compared to all independent expected hashes at revisions0..8.

Byte-identical regeneration SHA-256:
- oracle.blood efd0cc0f42c9e54ca4971b9df263fcc8cb19cd71402bb64e309d40e8135d10c1
- index-receipt.json 2630de53a1bf2302d0c90f963e148a5df280ccd9d90c488090f9bbd799cb7a63

Blood 0.0.22: **2/2 VM, 3/3 native release, compiler check passed, zero lint findings**. VM page/actual pinned record and canonical key/value
tests. Full native release test reconstructs actual verified archive
and exact catalogue, checks all 221 reverse hash lookups, actual
accepted/spent output and distinct DAA version lookups, stable file
publication/reopen, real eight-step reorg/advance, all nine exact
physical image hashes, stale plan refusal, idempotent retry and
checkpoint; fresh actual proof reconstruction verifies persisted
selected tip after restart. 16 sampled WAL frame prefix cuts preserve
exact old physical image; actual persisted torn tail returns old
diagnostic state and refuses clean tip/commit; catalogue corruption
refuses without mutating WAL. These are bounded simulated prefix cuts
and actual isolated files, not physical power-loss tests.

Run python generate.py then BLOOD=/path/to/blood ./test.sh vm|native
with writable dedicated workspace TMPDIR/native LLVM19. Test harness
uses actual original prior fixture source functions and byte-identical
previous dependencies; only temporary namespace/dependency deduplication,
no older source edits. Native proof is large; VM selected page/codec
tests do not claim full archive replay.

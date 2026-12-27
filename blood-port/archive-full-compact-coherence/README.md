# Exact archived full-header / compact-header coherence and first-persistence lineage

Additive read-only full header resolver on the **existing actual
durable native compact-header owner**, not a duplicate archive store or
an authoritative full compressed-header binary migration. No new physical
record schema. No current admission, UTXO validity, mining, signing, or
public peer claim. Full means complete original canonical BlockHash
preimage and all header fields/expanded parent levels, not the original
serde/bincode compressed-header RocksDB value.

## Source and boundary

Reuse the previous exact 1,200-header archive binary (708,426 bytes),
SHA256 6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25
and previous verified 13 source-derived physical compact records from
actual archived rows 0, 211, 320, 602, 603, 604, 605, 606, 607, 656,
657, 658 and 659. Previous exact source package already compiled the
original CompactHeaderData conversion method with an independent
std-only fixed-field adapter (not real serde/bincode), source receipt
and original source pins. Its physical index has original prefix 09
plus exact raw hash32 and source-derived 28-byte compact value.

New independent offsets.py validates all 1,200 original archive hash
preimages and derives selected frame offsets, lengths and all original
full header fields, including exact expanded parent levels, Merkle,
accepted-ID and UTXO roots, timestamp, bits, nonce, daa, blue score,
24-byte work and pruning point. OFFSET-RECEIPT.json holds only test
expectation metadata and locations; no new raw corpus. Native stage
generates only bounded ID→frame-location lookup. It does not copy
new archive bytes or supply raw full header output from fixture
literals. Source archive is previously captured original skip-PoW
Custom450 Devnet, not current authority. A header may exist in the
source without being in the requested persisted generation.

## New real read-only query

    full-index full-lookup /private/compact-header-index-lab-store ACTIVE_PIN REVISION HISTORICAL_PIN BLOCK_ID PINNED_ARCHIVE_HEADERS_BIN

- Existing bound() owner verifies complete actual native WAL, every
  historical compact record's exact auth/source digest and monotonic
  append-only invariants. Missing persisted compact ID refuses before
  using full source; source membership does not establish storage membership.
- Exact canonical absolute, nofollow/single-link bounded source read
  and full-file size, magic, count and SHA check. Select only pinned
  exact frame offset, ID and length. Uses existing native header parser,
  exact native keyed BlockHash, canonical re-encode equality, and same
  typed compact-value projection. Independently checked original
  source digest and projected compact digest; compare exact projected
  physical value with the actual cold stored one, not a guessed full
  header metadata row.
- Prove first actual import revision, predecessor generation, first
  generation and all 0..active generation hashes in the same
  fully verified journal. Reject earlier absent revision and old
  stale active pin. Full lineage seal is domain-separated KBHCFL01
  plus physical key, SHA256 of actual compact bytes, requested
  revision, first actual import revision, count, ordered generation
  hashes (u64 LE counters). This is consistency proof of the local
  durable storage timeline, not Kaspa DAG selected-parent lineage or
  current block validity.
- Return all full header fields/raw canonical preimage, exact
  compact physical key/value, source pin/index/offset, generation
  bindings and lineage. Re-open exact source and full bound journal
  before emitting result to reject drift. No write from the new
  query; previously existing private archive sidecar writer/recovery
  routes unchanged. Serialized lab, not authority/security from a hash
  alone or a concurrent arbitrary writer guarantee.

## Native proof

- 3/3 VM and 3/3 native release tests (two prior compact tests plus
  targeted original genesis first-presence lineage and mismatch controls).
  Check OK, zero lint. Full source 708,426-byte native file read and
  real persistence is tested by actual native processes, not simulated
  VM filesystem.
- 117 actual native process invocations, 67 success, 50 expected
  refusals; 49 exact full-source/physical-compact/generation-lineage
  responses compared field-by-field and full canonical preimage
  byte-for-byte to independent Python oracle. Every 13 selected
  archive header first persisted revision and active; earlier absent
  reads refuse. 14 retained generations. Deliberately import four
  records in distinct row order (659,0,606,320) in new actual sidecar,
  demonstrating the reported first revision is physical import order,
  not archive row ordinal.
- Whole source tampering (same-length, truncated, oversized, missing),
  symlink/hardlink, unknown/unpersisted header, invalid historical/
  active pins, valid physical CRC corrupt typed data and late corruption
  refuse. Old actual prior sidecar and prior reference archive unchanged.
- Verify read-only queries on all four previously independently crash-
  recovered actual stores. Additional four actual SIGKILL cuts during
  native insertion of original final header (three incomplete, one
  fully written). New query refuses even earlier valid headers during
  incomplete tail; exact old whole history recovers, retries without
  duplication, reopens exact complete physical bytes and first/active
  lineage. Every recovery ends with original exact final WAL SHA:
  1c489ca40569f03208870d5f3ef85cddefe0504224191160b4b63b758b96ff50.
- 1 external typed full lookup API positive, 2 private source/lineage
  compile refusals, 34 normal and probe exact staged Blood source files.
  Test-only barrier after real Stable sync and OS process termination,
  not hardware power-loss or live network testing.

## Reproduce

    BLOOD=/verified/blood RUSTC=/local/rustc ./verify.sh BLOOD_PORT PRIOR_SINGLETON_HISTORY PRIOR_COMPACT_HEADER RUST_REFERENCE PINNED_ARCHIVE_HEADERS_BIN NEW_SCRATCH [PREVIOUS_ACTUAL_COMPACT_RUNTIME]

Exact prior compact package manifest
bac1252f74aa32d7feee138596122a7c11efe8f54ce16f9e3f1867292a204518,
prior singleton package manifest
070b472d3207d4e864948cc9e15f3cd285e33176e4e683a7293ebbd6dd68bed6.
The verifier regenerates exact earlier original compiled conversion
receipt and independent locator receipt from existing source. Optional
previous actual compact runtime is opened read-only and its exact
physical checkpoint and WAL verified before querying; otherwise run
the previous frozen native verifier to produce that prior runtime
within new private scratch. No source archive copy; small malformed
input controls are private temporary files. Native Linux Blood0.0.22,
LLVM/Clang19, Rust1.85.1 and user/network/PID namespace isolation.
No network beyond loopback or production DB operations.

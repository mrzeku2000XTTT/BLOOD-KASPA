# Paired original ordinary/reachability parent row projection in existing archival compact journal

Additive, narrow typed archive relation-parent writer and native cold
historical reader. Same existing KBHCDAT1 private retained compact
header journal, same physical checkpoint and exact previous generation
identities. Extends it with paired original parent-record key/value
layout for **five complete ordinary direct-parent fixtures**, not
a new competing store, new source archive, arbitrary reachability
graph or current-network node/consensus authority.

## Pinned original source & strict scope

Rusty Kaspa v2.3.0 2607c4629fe3eddad4e957247c6955358fc96e04, original
relations.rs, header_processor/processor.rs, consensus/storage.rs,
processes/relations.rs, BlockHashes, database registry/access/key and
Cargo.lock source SHA pins. Actual extracted original DbRelationsStore
new(level=0), with_prefix(ReachabilityRelations), set_parents,
get_parents and original HeaderProcessor.collect_known_direct_parents
methods compile unchanged in independent Rust1.85.1 executable with
documented minimal std-only recording/access/container adapters.
Actual original registry IntoIterator extracted. This confirms physical
prefixes 12 00 (ordinary level0 parents) and 11 12 (reachability
relations parents), each followed by raw child hash32. Original
processor writes both known direct parent rows in its header commit.
BlockHashes is Arc<Vec<Hash>>. Independent Rust manual fixed-int
little-endian count u64 plus ordered hash32 entries agrees with
Python struct.pack and actual native Blood physical values. No real
original serde/bincode or RocksDB dependency available or executed.
Source-derived original relation value framing, not captured original
raw DB rows.

The original collect_known_direct_parents filters by known relations
and substitutes ORIGIN for an empty result (trusted-only behavior).
The comparison adapter models known membership with the existing
13-record compact roster; **compact membership is not original
persisted relations/reachability status**. This private sidecar only
accepts nonempty, unique, complete direct parent lists, with every child
and every direct parent compact row already physically present in
the same historical generation and in verified original pinned source.
It does not implement trusted filtering, ORIGIN fallback, parent
rewrites after pruning, full bidirectional children store, reachability
interval/tree/FCS records, original batch status/consensus admission,
concurrent locks, or actual selected-parent/ancestor semantics.
Both original parent prefixes are persisted only as a paired archival
projection. This scope is direct one-hop membership against the
previous authentic archival header source, not full transitive DAG
validation. Original header/compact current state remains untouched.

Exactly five previously verified source archive child headers (603,
604, 605, 606, 607) have all original level0 direct parent IDs within
the existing 13-record compact roster (602 already present, then
603/604 parents of 605/606/607). Other eight original roster entries
have absent/partial local parents or genesis ORIGIN edge and refuse.
Reference shows original filtered vectors for all 13 controls, but
only the exact complete nonempty parent vectors receive the native
sidecar allowlist. The actual full canonical header is re-opened from
the previous same exact 1,200-record Custom450 Devnet skip-PoW archive
SHA256 6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25
using previous source-backed full resolver. No additional corpus,
network or proof-of-work/admission claim.

## Actual native owner and invariants

Changes only private isolated stage of existing compact journal row
schema so old original compact-only snapshot/WAL bytes remain valid
and unchanged. Generation = count of compact records + count of
paired relations, rather than count of physical rows. Each new pair
is staged in one actual existing append_commit with ordinary put
ordered first, reachability relation put second, same parent bytes.
No remove, overwrite, partial pair or unrelated keys. Verify both
pair members present/equal, exact pinned child/parent vector,
distinct ordered known parent IDs, actual header/compact byte
coherence, and every child's/parent's compact row physically present.
Every historical complete image is validated for this property and
monotonic unchanged older rows before any lookup, including later
bad rows after requested history. Maximum 13 compact plus 5 pairs:
19 retained generations including original empty checkpoint.
Same existing nofollow bounded owner and explicit archive-only route.
A prior compact-only binary does not understand this additive paired
schema; this is an isolated private archive owner extension on a
copy, not a production format conversion or competing database.

    relations-index relation-plan /private/compact-header-index-lab-copy ACTIVE_PIN BLOCK_ID PINNED_ARCHIVE_HEADERS_BIN
    relations-index relation-apply /private/compact-header-index-lab-copy ACTIVE_PIN AFTER_PIN PLAN_PIN BLOCK_ID PINNED_ARCHIVE_HEADERS_BIN --archive-parent-pairs-only
    relations-index relation-lookup /private/compact-header-index-lab-copy ACTIVE_PIN REV HISTORICAL_PIN BLOCK_ID PINNED_ARCHIVE_HEADERS_BIN

Generation, expected after and plan pins are consistency checks, not
identity/access-control secrets. Read-only parent query validates
previous complete actual journal, full canonical source and stored
compact row. Both original physical relation key/value rows, exact
ordered parents and both first-presence lineage seals are returned.
Pair absent before persistence refuses, source alone is not persisted
lineage; earlier known parent membership must exist. Original compact
and full resolver queries still work after extension. Prior exact
recovery owner for incomplete WAL suffix uses same immutable quarantine
and whole prefix restore; retry only with exact original pair plan.
No production, arbitrary concurrent writer or hardware power-loss
claim; single-writer private lab.

## Verification

- 4/4 VM and 4/4 native release tests, zero lint and clean check.
  Existing prior three tests plus strict pair/key/value/duplicate,
  half-pair and orphan controls. Actual original compiled method
  comparison + independent source metadata offset receipt.
- 178 actual native process invocations (86 success, 92 expected
  refusal exits), 44 exact cold parent responses. Ten paired original
  parent-record physical rows persisted across five actual native
  journal appends. 19 retained generations. Original compact checkpoint
  and previous 13 complete frames byte-identical. Previous externally
  provided actual full and reordered compact stores remain read-only.
  Five full-header cold responses still exact after extension.
- Negative original incomplete parent lists and known child with
  missing direct parents in separately previously verified reordered
  compact source store, absent before append, source-only/unknown
  historical relation refusal, stale plan and generation, valid CRC
  half pair, wrong/mismatched values, complete-value orphan pair
  injected without parent compact records, corrupt late frame even
  when accessing an earlier generation.
- Actual 10 SIGKILL stable cuts of final complete dual-record append
  after 17 prior committed generations. Nine incomplete cuts refuse
  read/write, exact raw quarantine+complete-prefix reconciliation then
  retry; final complete cut cold re-opens and refuses duplicate. Both
  paired rows always appear together. Every recovered final WAL equals
  independent exact CP/WAL/CRC/ordered-operation oracle:
  d5fd01be5e7a12ff0737237a36b4d6519af35c4f8f0c2e39460f05b9ec79b689.
- One external read API positive and two private plan denials; 37
  exact staged Blood files per normal/probe. No new network, current
  authority or real credentials; actual process termination, not
  hardware power failure.

## Reproduce

    BLOOD=/verified/blood RUSTC=/local/rustc ./verify.sh BLOOD_PORT PRIOR_SINGLETON_HISTORY PRIOR_COMPACT_HEADER PRIOR_FULL_COHERENCE RUST_REFERENCE PINNED_ARCHIVE_HEADERS_BIN NEW_SCRATCH [PREVIOUS_ACTUAL_COMPACT_RUNTIME PREVIOUS_ACTUAL_REORDERED_STORE]

Previous source package manifest pins: singleton history
070b472d3207d4e864948cc9e15f3cd285e33176e4e683a7293ebbd6dd68bed6;
compact header
bac1252f74aa32d7feee138596122a7c11efe8f54ce16f9e3f1867292a204518;
full compact coherence
022f285a979043152696a882390e694e789c027d59a9c705701456f40bc2af05.
Optional prior actual physical stores are independently byte-checked and
opened read-only. If omitted, previous full coherence verifier rebuilds
them once using same original archive; no new captured corpus required.
All source/ref hashes, exact offset/reference receipts and native
physical receipt regenerate offline. Blood0.0.22, LLVM/Clang19, Rust1.85.1,
Python3, Linux isolated user/PID/network namespaces.

# Native archival selected-header index linked to durable recovered pair

Stable official Rusty Kaspa v2.3.0
2607c4629fe3eddad4e957247c6955358fc96e04. Additional bounded durable
state/index capability toward the North Star, not whole-release parity
or a current TN10 selected chain, RPC service, or independent node sync.

Positive scope is exact original public Custom450 Go Devnet skip-PoW
point206 archive, same 68 threshold-selected IDs and 198 actual archived
UTXOs as the independently verified previous combined archive recovery.
Unlike the earlier archive-persistent-chain-index (different 221-row
full-catalogue architecture and 211..221 active snapshots), this adapter
indexes **only** the immutable selected chain of an actually recovered
point206 diagnostic. No duplicate full branch catalogue, reorg, UTXO
index, proof validation, or current state authority.

## Native storage and recovery

- prepare requires the existing private Recovered from successful
  actual archive pair disk recovery, never a caller-authenticated
  report or active-state flag. Bind its exact pair pin, historical
  checkpoint, durable generation, archived source, previously verified
  selected-roster pin, point and original UTXO/sequence roots.
- Exact original ordered canonical selected headers (genesis to point,
  68) hash to prior recovered selected roster (reverse order, exact
  KBAPSEL1). Check same exact canonical BlockHash, first-parent link,
  root and sequence on the point. Earlier independent archive proof
  already derived highest-work selected qualification; this package
  does not infer actual current selected ancestry or historic acceptance
  from canonical links alone.
- Isolated header index marker KBAXIDX1 retains those original canonical
  preimages and asserts equality to the independently held index content
  digest. The physical row map uses existing exact supported
  SelectedChainStore key shapes: prefix20 + LE u64 selected index ->
  block hash; prefix21 + block hash -> LE u64 index; prefix22 ->
  highest index. All 68 forward/reverse pairs and highest index, plus
  existing opaque marker slot: 138 exact rows. Existing general Store
  codec/WAL unchanged. These are archive-relative indices in a separate
  scoped diagnostic file, not the real Rust virtual selected-chain DB,
  pruning retention map or a live chain status table.
- Actual journal.create_pair writes a stable immutable index snapshot
  and empty WAL anchor into two additional create-only diagnostic files
  in the same disposable directory convention as the earlier recovery
  layer. A private, stable unsymlinked ancestor/single-writer contract
  applies. No overwrite, repair, actual node path, or active pointer.
- reopen requires a separately re-opened private recovered archive
  pair and independently pinned index digest; does not take original
  header row list or Plan. Actual journal.recover must be revision0,
  exact complete zero-frame WAL anchor, 138-row snapshot. Parse stored
  marker, verify pair generation/root/history and exact selected
  canonical headers, check every forward/reverse pair, highest index
  and original source roster. Reconstruct exact canonical storage image
  using existing native Store and compare all bytes. Foreign coherent
  but incorrectly mapped image, torn WAL, wrong index pin or stale
  paired scope fail read-only; no fallback.

## Exact query and locator

by_hash and at read the actual recovered selected forward/reverse
maps and return exact original archival canonical header, local index,
original declared UTXO/accepted-sequence/body roots, DAA and blue
scores, and previous selected parent. Unknown IDs return unavailable
(None) in this selected-only scope, never a global absence or
authenticated consensus block status. Known original nonselected
branch and actual configured stable TN10 genesis are unavailable.

locator accepts explicit known archival lower and upper endpoints.
Port the exact logarithmic known-endpoint loop in
consensus/src/processes/sync/mod.rs
create_virtual_selected_chain_block_locator: newest-to-oldest sample,
steps 1/2/4/... then include low; reversed range refuses. This is
not the protocol's current pruning-point locator or default virtual
chain tip. One deliberate fail-closed difference: upstream returns
singleton when the two input hashes are equal before checking chain
membership; this scoped archive query requires both IDs known even
for equal endpoints. No arbitrary foreign endpoint is synthesized.

## Reproducible evidence

    python3 verify.py --source /hydrated/original/rusty-kaspa \
      --upstream /exact/stable-v2.3.0

Uses the exact prior independent archive and combined pair fixture
generator, separately checks all 1,200 original BlockHash/source
identities and 68 original selected rows against original highest
blue-work/hash direct-parent links. Exact stable upstream selected-
chain store and U64Key sources pinned; independent Python image,
marker, CRC and WAL pin. Compiles the unmodified pinned upstream
locator method on a typed read-only Store double over exact actual
archived hash rows, comparing all 4,624 known endpoint pairs with
independent Python (valid sequences and reversed errors). Not an
execution of the full Rust node or RocksDB. Native Blood exercises
262 known endpoint cases selected from that oracle and actual
reopened physical map; VM is pure path guard only because the
existing recovered pair uses actual host filesystem effects.

Native actual temporary pair recovery plus new archive index disk
creation and reopen (10 transient files total) checks all 68 hash
and ordinal exact canonical records, unknown foreign and actual
TN10 hashes, stale/foreign digest, independently encoded coherent
wrong reverse index with valid WAL anchor, torn journal, no silent
repair. Final original index restored and reopened; isolated files
removed by verifier. No actual node state, keys, signing, mining,
funds, public peers, mainnet, or remote modifications.

Exact independently expected digest:
1508229f1b2fafe439a0ac66695d71c96745ea94252d5290be119e95b228ad64
Image:
5500625c6e017286843cdf8813ce826a1dfa2baa16d62a0a5f775bf59c715df1
WAL:
05ed3c1b1b4c4bc606f22550ed149e85be8a4ab2310495a4ec730e6d1a9c0245

See VERIFICATION.txt. Scope limited fixed archival index; no claim
current selected-chain indexing, full node startup, or new overall
parity estimate.

# Original mempool block notification, acceptance cache, and archival reorg

Standalone Blood-native **original full block-notification policy**
comparison, reusing earlier exact source-based orphan population,
post-validation, rooted signed transactions and archive transition
work. No state mutation, current network authority or live mempool.

## Important upstream separation

Original MiningManager::handle_new_block_transactions in
mining/src/manager.rs contains an explicit TODO to verify the block
transactions against virtual acceptance data; original
Mempool::handle_new_block_transactions itself simply consumes the
caller's block list after element zero (coinbase) and treats each
ordinary transaction ID as a cache notification. That cache is not an
authoritative list of transactions in selected branch or virtual
accepted past. Original AcceptedTransactions::add overwrites the
notification DAA on every repeated ID, Boolean true only on first
insertion. It is an informational expiring cache, not a consensus
commitment or durable state. The examined upstream cache removal path
is expiry, not an immediate inverse update on selected-chain rollback.
Separate high-priority manager revalidation is population-only, as
already verified in the earlier package.

The bounded control model mirrors original callback:

- Ignore index zero. For each remaining transaction in supplied order,
  if not currently orphaned, remove matching main transaction
  noncascading. Preserve its main dependents and update orphan cached
  root slots with original main removal rule. Otherwise preserve
  dependent orphans of matching accepted orphan.
- Find main-pool outpoint owners of notified ordinary inputs, remove
  conflicting main roots and transitive main dependency closure
  regardless of priority. Deduplicate conflicting owner IDs.
  Preserve original same-pool orphan-cascade scope: removing a main
  root absent from orphan pool does not magically make it an
  orphan-root BFS seed. Then remove matching accepted orphan
  noncascading.
- Insert or refresh accepted-ID cache, then original accepted-output
  orphan population: fill missing input slots only, in output order,
  use exact producer value/script/covenant with UNACCEPTED_DAA_SCORE,
  release only completed orphan, drop already-cache-accepted or
  high-priority forbidden conflict, otherwise return for later
  full post-validation. Low priority permits RBF count-wise; high
  forbids it. A release earlier in a block can be cache-accepted
  later in same block: subsequent post-validation must recheck cache.
- Counters measure all ordinary notifications including repeats,
  first-time cache insertions only for accepted count and associated
  input/output counts, main/ready/orphan/cache samples after each
  block callback. Samples are not rewritten by later expiry routine.
- Cache unaccepted filters IDs in caller order, including duplicates;
  unknown additionally excludes main/orphan IDs. Expiry requires DAA
  and wall-clock scan gates, strict daa > stored_daa + age with
  saturation, and updates scan clocks only when scanned. This
  removal is separate from actual rooted eligibility.

block_event_control, notify_control_block,
expire_control_notice_cache, block_cache_unknown/unaccepted and
inspection operate on opaque bounded review state. Only Control
may supply arbitrary notifications and clock values. Exact source
notification output fields and cached slot data are exposed as
diagnostics, not new signed transaction authorization.

## Actual archived sealed accepted-source lifecycle

review_archive_block_lifecycle requires an actual earlier sealed
PromotionSession plus its exact native forward and rollback
PromotionSteps. Validates old/new roots, source row/block IDs,
tracked canonical bytes, revision, complete path and actual
accepted-source proof. Only accepts an initial archive checkpoint
with empty local accepted registry, so cache timeline is defined.
Supplies actual ordinary accepted-source spends' input records in
original input order and exact output records to private original
callback model. Deliberately excludes child's own cryptographically
verified but unapplied tx, unlike blindly feeding an arbitrary full
block. For this counterfactual accepted-source review, all groups
are notified at actual accepting child DAA690, not an assertion
that original historical node saw those blocks arrive at that DAA.
The reference adapter uses each original source's coinbase as
ignored row zero. No public peer receipt or observed historical
wall clock claimed.

Actual native public Custom450 688→691, 1,158→1,164 UTXOs,
DAA686→690. Four accepted source ordinary IDs in merge order
688,690,687,689; source710 stays in main; two original missing
candidate orphans tracked. Original accepted-output callback
releases source694 when actual source689 output1 arrives, exact
provisional DAA u64::MAX, 10,999,999,999 sompi and script.
Prior sealed native acceptance+promotion validates the **same**
original signed descendant in new rooted state (DAA690, fee2,
normalized mass2036), so its provisional slot is never conflated
with authenticated membership. Actual unrelated orphan1984 remains
missing. Own child691 transaction excluded. Receipt verifies four
source IDs, all native exact counters, source order and original
released/retained slot data.

Actual rollback 691→688 restores original source689 input and
stronger rooted validation verifies unchanged original signature and
fee2/mass2036. However the original callback's separate notification
cache still filters its ID. Wrapper exposes this distinction, not
automatic re-add. At synthetic clock age equality DAA810 (cache
added at690, interval120) with scan gate elapsed, all observed IDs
stay cached. Separate synthetic age-past branch DAA811 removes
them, and original unknown-ID filter becomes eligible for new
preflight for source689. This artificial timer does not move actual
archive root or claim observed UTC/DAA progress. Actual rooted
rollback remains at DAA686 and independently authenticates source689:
both layers are required for a legitimate re-add decision. No
actual transaction insertion, replacement, live relay or broadcast.
No new raw capture; all original data from prior public archive.

## Tests and exact original source

Compiled original Rust handle_new_block_transactions,
remove_double_spends, accepted-cache add/len/unaccepted/expire,
and mempool unknown/unaccepted methods alongside original main and
orphan removal, owner lookups, orphan callback, RBF counts, ready
counts from previously pinned exact source. Small std adapters
provide field shape, bounded source map relationships, counters,
and controlled clocks. Original source methods used, not new Rust
engine code. Earlier formatting-only adapter adjustments for std
fixture byte-array IDs preserve branch semantics. Original
conflict-root iteration is HashSet-order unspecified; Blood uses
stable sorted IDs, compares exact closure/returned release order
without requiring ambiguous hash iteration order.

**12 cases, 41 original Rust/Python transitions**: ten synthetic
controls and two exact archived source grouping/timer cases.
Independent Python/Rust agree notified main/orphan removals,
successful releases, retained exact slots, full cache ID/DAA map,
counters, ordered filtering and expiry gates. Blood also verifies
diagnostic drop/cascade/fill reasons independently, repeated
cache refresh without incrementing accepted count, index-zero
skip, accepted-main noncascade/dependency reclassification,
accepted-orphan preservation, same-batch release then cache
acceptance, high/low conflict checks, missing/duplicate expiry
boundaries, actual accepted/rollback root and signed re-add
eligibility. This tests exact bounded original policy, not whole
production asynchronous manager/consensus or RocksDB/index writes.

Separate from Storage/Blocks archival acceptance index (other
bounded corpus scope); no prior acceptance-index, RPC, or archive
persistence changes. Source-only, no keys, signing, real funds,
public peers, network, nonce search, or current state writes.

## Reproduce

    python3 blood-port/cli-replay/fetch_public_corpus.py
    bash blood-port/archive-mempool-block-event/test.sh

Fresh original method compilation:

    RERUN_RUST=1 RUSTC=/path/to/local/rustc bash blood-port/archive-mempool-block-event/test.sh

Blood0.0.22, native LLVM/Clang19, Python3 Linux unshare, original
Rust1.85.1 with let-chain compatibility. Independent public archive
input SHA and all source method pins in block-event-oracle.json.
Exact source-stage receipt; no prior package modified or executable
shipped.

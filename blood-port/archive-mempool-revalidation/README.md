# High-priority mempool revalidation, archival-only

The original Rusty Kaspa v2.3.0 manager calls this operation
`revalidate_high_priority_transactions`, but it is important to read what it
actually calls: **populate_mempool_transactions_in_parallel**, not the
separate full consensus validation operation. In the original virtual
processor it only fills remaining missing UTXO entries. It does not
recalculate fees/storage mass, check maturity or verify signatures in
this phase; the original cached fee and all mass fields remain unchanged.
The existing original pool update replaces the transaction's cached
entry data and adjusts the estimated byte count, without rekeying its
existing ready frontier. Do not confuse this original population refresh
with fully verifying an archival transaction or authorizing today's
mempool.

This native Blood package provides two separate review paths:

* **review_control_revalidation:** bounded immutable descriptor model
  with explicit high-priority snapshot order, accepted cache, missing
  entries in the new UTXO view, optional prepopulation/preupdate
  removal races and an explicitly synthetic non-missing rule-error
  injection. Low-priority candidates are not revalidated, but still
  supply provisional outputs and participate in dependency removals.
  Clears stale candidates' slots, preferentially populates exact
  existing main-pool producer outputs with the UNACCEPTED_DAA_SCORE
  sentinel, skips a fully provisional-populated transaction without
  updating its stored slots or emitting its ID, otherwise collects
  original non-contextual mass chunks (exclude the threshold-crossing
  item unless it is the first item of a chunk; advance even for
  oversized mass). The reference transient cofactor is 0.5, and
  storage mass does not affect chunking.
* The consensus population callback fills all possible entries and
  returns the missing-outpoint result if even one is missing. It
  prefers existing provisional values. All callbacks complete
  before the manager's write phase. A missing-outpoint result removes
  only that candidate, retaining main redeemers (with old cached
  slots, just like original) and exposing their ready dependency
  reclassification; another rule error removes it and all transitive
  main redeemers. The latter branch is tested by **controlled error
  injection** only: the real original virtual population method has
  no ordinary non-missing error path.
* Present successes replace stored cached slots and update estimated
  bytes; concurrent removal suppresses advertisement. An accepted
  cache hit wins before the absent-main check. Topological ordering
  includes direct high-priority-to-high-priority edges only: the
  original source comment notes a low-priority intermediate can
  allow an already-advertised descendant to be subsequently removed.
  We test that exact case; no actual advertisement is sent.
  For explicit independent order the Blood model has deterministic
  sibling traversal; original Rust uses HashSet order so tests avoid
  dependence on ambiguous sibling ordering. Maximum64 entries, 16
  input/output slots per entry, bounded source data; no real parallel
  worker/lock timing or production heap estimation.
* **review_archived_revalidation:** only accepts the prior opaque
  actual PromotionSession and verified adjacent PromotionStep. Compares
  exact roots, row/revision, canonical tracked bytes, statuses,
  prior history prefix, policy and actual selected parent proof.
  Designates all old ready fixture candidates high for this local
  counterfactual evaluation, with actual accepted cache and exact
  authenticated destination UTXO population. Scope is sealed
  archival comparison; controlled synthetic inputs cannot be routed
  into it. Runs the original population-only review, then separately
  invokes the existing stronger Blood root-bound validation with
  genuine signatures, input availability, coinbase maturity, fee and
  normalized/contextual mass. Receipt explicitly marks both outcomes.
  Neither path alters previous pool/state or creates a live write
  capability. Results are diagnostics, not authority tokens.

## Independent evidence

Original Rust methods are compiled verbatim, except adapting visibility
of pub(super) in the standalone module, from pinned source files:
manager's full revalidation loop and chunk boundary, actual owned
topological iterator, mutable transaction clear/verifiable/fully
populated, original normalizing maximum, original mempool slot
population and main/virtual population adapter, original virtual
UTXO fill, original manager removal orchestration and BFS, original
transaction pool removal and update. Small std fixture adapters
supply the transaction and record field shapes, clock-free log
handling, bounded chunk adapter, isolated sequential population
callback schedule, deterministic high snapshot order, pre/post
removal fixtures, empty orphan pool, actual main dependency/spender
map shape and a narrow ready frontier map. Original manager, removal
and population fn bodies operate on this adapter; full production
mempool service lock/scheduling/storage and consensus validation
were not compiled as a whole. The prepopulated script-dependent
variable byte component matches original 35-byte inline threshold;
fixed base size is a fixture number, not production memory size.
Original HashMap/HashSet unordered edges do not require an exact
sibling ordering in the tests.

The original Rust reference and independent Python oracle agree in
15 bounded cases (13 synthetic controls plus two actual archival
transition data comparisons), including empty/no-high, stale slots
and byte-size refresh, non-contextual chunk strict threshold and
oversized single transaction, all-provisional non-update, no phase
when no callbacks, partial UTXO restoration, missing noncascade,
general injected invalid cascading, high-low-high stale
advertisement, accepted-cache priority and concurrent removal races.
The Blood VM/native tests compare detailed events, slots, fees,
mass fields, chunk/advertisement order, survivors, ready IDs and
before/after byte accounting.

Actual public Custom450 archive root688 has 1,158 UTXOs, DAA686.
The existing native verified transition to root691 has 1,164 UTXOs,
DAA690 and four actual accepted source transactions (688,690,687,689).
All four are skipped by original accepted-cache gate. Original
signed source710 remains available, original population refresh and
strong full validation agree, fee2/mass2036, exact original digest.

At root691, source694's original signed parent689 output1 is rooted.
Original child691 own source transaction was cryptographically
verified but is not an accepted source ID. Both are ready under
the bounded archive fixture at DAA690. On the actual verified
rollback to root688:

* Source694's original prior record is absent (authenticated
  absence), so original manager's missing-outpoint branch removes
  only it; stronger Blood rooted validation also reports
  MissingAvailability. No new signed data is created.
* Original source691 still has its exact coinbase input rooted with
  DAA488, but maturity drops from 202 to 198, below this historical
  archive profile's 200. Original population-only refresh retains
  and returns its ID; stronger rooted policy refuses CoinbaseMaturity.
  This concrete difference is not a claim that Rust accepts an
  immature transaction into a new block; the compared routine simply
  does not recheck it. No unsafe emulation as actual spendable status.
* Source710 remains genuinely available and strong recheck verifies
  the same original Schnorr signature and digest, fee2/mass2036.
  Actual promoted/rollback session remains unmodified.

Recorded fixture roots and exact canonical original IDs, inputs,
witnesses, slot metadata, original reference pins and all output
comparisons are in `revalidation-oracle.json`. Source-only; no
private keys, current funds, signing, custody, public peers, current
sync/admission, broadcast, mining, nonce search, durable state
mutation or actual live mempool insertion/removal. This is a precise
local staging/review behavior comparison on public historical data,
not a complete Kaspa node.

## Reproduce

Fetch pinned public original source and archive corpus:

    python3 blood-port/cli-replay/fetch_public_corpus.py
    bash blood-port/archive-mempool-revalidation/test.sh

To freshly compile exact original methods with local Rust:

    RERUN_RUST=1 RUSTC=/path/to/local/rustc bash blood-port/archive-mempool-revalidation/test.sh

Blood0.0.22, native Clang/LLVM19, Python3, Linux unshare. Default
reproduction independently recomputes Python oracle and checks source
pins and committed original Rust comparison. The optional run
compiles pinned original methods in isolated scratch using the
local Rust1.85.1 toolchain (let-chain compatibility feature only).
No previous package changes or native executable shipped.

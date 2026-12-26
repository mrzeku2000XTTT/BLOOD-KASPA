# Bounded original mempool expiration, orphan eviction and dependency review

Blood-native **offline policy projection**, not a live pool, actual network
admission, signed transaction construction, or a write to UTXO/disk state.
The root-pinned archive scope consumes a prior sealed `Pool`, authenticated
`Bound` and `FullState`. It rechecks all ready candidates' actual signatures,
fees, mass and membership through the previous priority gate, and requires
actual canonical isolation plus authenticated absence for missing orphan
outpoints. Orphan signatures with missing predecessors are not claimed
verified. Explicit caller-provided arrival DAA, high/low priority and clock
values are counterfactual review conditions: they are not recorded historical
mempool arrival times. Every report remains `current_admission=false`.

## Policy

* Rust configuration derives the main transaction age (24 hr), scan interval
  (60 s DAA and 60,000 ms wall clock), orphan age (60 s) and scan cadence
  (10 s DAA only), and accepted cache age (120 s) plus 10 s dual scan.
  `source_life_defaults` supports bounded positive 1–1000 ms block periods
  (the actual Custom450 override is 1000; TN10 profiles are not active).
* Main and cache scans require **both** DAA and milliseconds thresholds.
  Orphan scans require only DAA. All thresholds use saturating u64
  addition. The expiry age comparison is strict greater-than; equal age
  survives. Scan clocks advance even when there is nothing to expire.
  High-priority entries do not directly expire. Original main expiry manager
  removes selected low-priority entries **and all same-pool descendants**,
  including a high-priority descendant of an expired low ancestor. Orphan
  expiry removes only the low expired entry, not its redeemers.
* Accepted transaction expiry is **cache eviction only**, never undoing
  consensus acceptance. The previous sealed original acceptance registry is
  not mutated; neither are the ready entries or orphans in the prior Pool.
* Orphan insertion controls check disabled pool first, then duplicate,
  noncontextual normalized mass, conflicting previous outpoint, and capacity,
  matching the source sequence. Capacity evicts the first low-priority
  entry found in a supplied complete iterator order, preserving its
  descendants. All-high capacity rejects; a lowered capacity may first
  evict low entries and subsequently fail when only high remain. This
  partial result is an offline projection, not a disk mutation. Actual
  production HashMap order is unspecified; no random victim identity is
  claimed. `review_orphan_room` can review an archive's actual roster,
  whereas inserting arbitrary controls is prohibited in archive scope.
* Ready-capacity planning controls use the actual sorted ready (parent-free)
  frontier and skip high-priority entries or any entry whose descendant
  closure contains a pending transaction's parent. The original compares
  binary64 fee per normalized mass, permits equal-rate eviction and
  returns the smallest usable root prefix using root sizes/count only;
  after the prefix has been found the original caller removes each chosen
  root's descendants and stops early if enough room. Our offline review
  returns both the selected prefix and the actual projected removal set;
  does not insert the pending transaction or modify the model.
  
  Estimated heap-memory bytes in Rust depend on `size_of` and pointer
  representations. Controls therefore supply independent estimated-byte
  values; real archive wire lengths are **not** reported as Rust memory
  estimates. Exact current memory-estimator parity and archive ready-byte
  eviction are deliberately unsupported.
* Coherent bounded dependency graphs only: <=64 entries per main/orphan/cache
  group, <=16 input/output points per entry, duplicate spend, same-pool
  invalid output, cycle and overlapping identity rejection. Parent and
  descendant relations are same-pool; cross-pool orphan waiting diagnostics
  are separated. Original BFS starts only if the root is present in that
  pool, so removal of an external ready parent does not imply an orphan-tree
  cascade. No provisional input is authorized. Identity list outputs are
  sorted for reproducible set comparison, not the original HashMap traversal
  order. The original pool's exact concurrent behavior, cross-thread
  revalidation, RBF, provisional unaccepted UTXO admission, and arbitrary
  size remain separate work.

## Original archive and native evidence

* Root688, DAA686: six actual independently verified original signed ready
  entries and two actual missing-input isolates (the later original row694
  spends a ready source689 output, source1984 is unrelated). With explicit
  simulated arrival and priority, one low orphan expires, five low ready
  entries expire, the high ready and high orphan survive, and the old
  source689-parent wait edge disappears only in the projected view.
* Root691, DAA690 read directly from the original gzip header: actual
  accepted-child proof roots four accepted IDs and the previously missing
  parent output. The genuine signed descendant is now verified ready at this
  actual root; no unconfirmed parent construction. The simulated accepted
  cache retains all four at exact age boundary and expires all four
  subsequently, while the original acceptance registry remains unchanged.
* Control graphs demonstrate orphan ancestor eviction without redeemers,
  high-priority descendant removal from a low ancestor in the main pool,
  dual-clock gating, DAA regression, saturation at u64 maximum, duplicate
  before mass rejection, mass/double-spend/disabled/full, partial orphan
  eviction on capacity refusal, protected ancestor, equal feerate,
  insufficient fee, high-only pool, no eviction, and early-stop cascade.
  The ready-capacity early-stop control selects two roots under the
  conservative preflight, then removes only the first root + its high
  descendant (2 records), leaving the second selected root in place.

Exact original Rusty Kaspa v2.3.0 method bodies are loaded from pinned
public source into scratch, not shipped as production Rust code. The local
Rust compiler 1.85.1 compiles them with a std-only fixture adapter: BTreeMap
for deterministic valid iterator order, original checked parent/BFS,
orphan add/remove/index/expiry/limit operations, main collection/limit,
and acceptance-cache expiry, with explicit clock and supplied estimated
bytes. The original let-chain syntax is enabled in that reference-only
compiler using its feature gate. Manager's projected root/descendant
union and early-stop caller are adapted around the exact extracted
methods. This is not a full Rust node or actual production randomness.
The independent Python graph oracle and original compiled reference
agree on all 32 outcomes of 17 cases. Blood reproduces those exact
sets, clocks, statuses and selection prefix. Check and lint zero, VM
1/1, native release 2/2, four external-package compiler privacy probes
refuse forged lifecycle scope, sealed projection/scan token reads and
private archive issuer invocation. No authority to write is issued.

## Reproduction

Fetch only pinned original corpus with
`python3 blood-port/cli-replay/fetch_public_corpus.py`. Use local
Blood 0.0.22, Clang/LLVM 19 native, and run
`bash blood-port/archive-mempool-expiration/test.sh`.
Default independently validates committed original Rust results and exact
source pins. To freshly compile those original method bodies offline use
`RERUN_RUST=1 RUSTC=/path/to/local/rustc bash .../test.sh`, preferably
the verified 1.85.1 toolchain. It compiles in disposable scratch and an
isolated network namespace. No real signing, external peers, subprocess
broadcast, actual pool admission, mining or existing source changes.

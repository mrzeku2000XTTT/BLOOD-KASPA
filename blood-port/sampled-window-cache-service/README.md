# Sampled-window memory cache and intermediate-ancestor inheritance

Blood0.0.22, original Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`. Actual native conditional
sampled-window service, not a new current-state authority wrapper. The
previous DAA/PMT cache-miss ports walked to full/Genesis/Origin/work
cutoff and the parent-cache ports covered a direct selected-parent hit.
This service adds **intermediate ancestor cache inheritance**, the exact
original caller cache lifecycles and source-bound invalidation. No new
difficulty formula or PMT arithmetic: reuse byte-identical prior
`varying-window-hashrate/window.blood` heap helpers and
`archive-context-windows/windows.blood::sampled_target/sampled_pmt`,
including exact prior compact target/work modules.

## Conditional cache API

`open_cache_source` binds ordered header/GHOSTDAG metadata, actual
compact bits, configured genesis index, exact full sampled rules and
independently expected source SHA-256. Source and Book are private-field
objects with no exposed mutable cache-entry map. The supplied
metadata/expected source pin cannot independently authenticate a real
consensus history; caller must supply a verified complete predecessor
context. This library never claims adoption. A stale source book or
rule mismatch refuses Binding. Genesis DAA base can be nonzero (e.g.
mainnet); genesis work/blue score remain zero. Both sampled kinds have
separate banks keyed by owner ordinal only within that immutable
source. A new source snapshot requires a separately bound new book.
No automatic cache migration across changed source/config.

`derive_sampled` binds exact kind, current GHOSTDAG owner, selected
parent, cache probes, current local sampled/non-DAA members,
retained ordered window, stop, intermediate anchor, source, DAA/bits
or PMT. Sampling is selected-parent first then descending merge
members, uses each owner's DAA blue floor from difficulty full
window and selected-parent DAA + eligible index, with original sample
interval; PMT uses the same DAA eligibility floor and distinct sample
interval. It checks owner DAA increment and invokes prior exact
numeric implementation on the resulting roster. No duplicate formula.
Report does not grant status or authority; CachedTrace is private-field.

- Original initial selected-parent cache lookup occurs only after
  Genesis/Origin checks. If parent cached and no local samples,
  original Lazy returns the exact same Arc; Blood preserves identical
  membership and reports ParentReused. If any local sample attempts
  a push, branch is ParentCloned, even if none ultimately enter the
  bounded heap. Blood uses value-vector ownership and does **not**
  claim original Arc identity reuse or zero allocations.
- On a direct cache miss, push full initial local sampled set, visit
  selected-parent chain. Test Origin/Genesis then work cutoff before
  processing a deeper owner's mergeset. Push that owner's sampled
  members in order (stop attempts after first that cannot enter);
  **then** check the deeper owner's selected-parent cache. Inherit
  the exact union/top-k of retained current heap and ancestor heap,
  and stop. Underfull ancestor entries (including empty) are legitimate
  when derived from complete genesis-rooted history. Missing ancestor
  data is not transformed into Genesis. Existing private heap helpers
  perform ranked bounded push; a duplicate ancestor merge refuses.
- `precache` stores only a freshly internally derived private trace
  under its source and kind; never arbitrary caller-supplied windows.
  Original header processing inserts whichever computed window exists;
  this is the pure cache action, without actual header commit or
  consensus database.
- `known_pmt_review` first checks *known header's own* PMT cache and
  uses exact prior arithmetic, or computes and stores on miss as the
  original method. `cache_changed_sink_review` skips when old and new
  sink are identical; changed sink populates only absent banks. Both
  expose exact query probes for verification. It is not a virtual
  acceptance or sink election operation.
- `invalidate_cached_owner` removes both DAA and PMT entries
  (original pruning-processor behavior even when traversed block is
  retained). Removes cache entries only, never headers, pruning
  UTXO, state or other durable files. The separate source is immutable.
  Original typed CacheStore wrapper's `get`, `insert`, `remove`
  and `contains_key` bodies are exercised against an explicit
  deterministic std backing adapter, not actual random memory store
  policy, RocksDB or actual pruning processing.
- Additional bounded safeguards: at most 128 cached owners per bank
  (caller-selected limit), FIFO local eviction, 32,768 metadata rows,
  2,048 merges per owner, 262,144 total merge rows, <=661 cached rows
  per window, bounded sample/profile dimensions. The FIFO policy is
  explicitly **not** upstream memory-pressure/random eviction parity.
  Eviction changes performance only when complete correct source
  remains available. There is no production cross-generation cache
  migration, authoritative current predecessor evidence, or durable
  cache persistence. No current import/status/write or network.

Pinned original source:
- [window manager](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs)
- [block-window typed cache wrapper](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/model/stores/block_window_cache.rs)
- [header processor optional cache insertion](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/header_processor/processor.rs)
- [virtual sink cache](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/virtual_processor/processor.rs)
- [pruning processor cache removal](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/pruning_processor/processor.rs)

## Exact differential results

Independent Python metadata preparation from 321 actual original
Custom450 headers (genesis and 320 rows), exact source-pinned skip-PoW
fixture. No body acceptance replay. Reused prior independently derived
direct-parent blue-work/hash GHOSTDAG contexts; compute Python
full-parent sampled top-k and exact independent target/PMT formula,
plus cache probe trace and bank counts per operation.

Compile actual original complete window manager and wide arithmetic
methods through prior checksum-pinned std-only original contextual
adapter; add original `calc_past_median_time_for_known_hash`, typed
cache wrapper methods and verbatim `cache_sink_windows`. The mock
stores record lookup keys and Arc identity, do not authenticate
status, implement original memory allocator, or execute a live
virtual/pruning processor. Rust vs independent Python **29/29**
operations, exact output digest
`3945cb1274f4dccbf640443022332f056c593e832abe5d3fb71104d518af0e6d`.
Blood independently matches actual retained rosters, all probe
traces, numerical result values, per-bank counts and original branch
outcomes. Original measured Arc reuse once, four intermediate hits
(two full windows and two short/empty caches).

- Actual row320 untouched cold DAA and PMT need 25/94 lookup probes.
  Direct selected-parent316 hits require one probe each; DAA clones
  and PMT reuses because no local PMT sample. After invalidating 316,
  cached ancestor313 cuts both full-window searches to 3 probes;
  DAA/PMT retained 32/27 rows and exact values are unchanged.
- Individually caching only ancestor DAA leaves PMT fully cold
  (no accidental cross-kind inheritance). Removing ancestor313
  restores exact cold lookup counts and values. Actual row20
  inherits short ancestor11 DAA4 and PMT0 entries correctly;
  output has DAA9/PMT1.
- Known-header PMT for row283: cold original owner's query plus
  selected-parent probes, then warm owner's single probe; identical
  exact median 1231006646650. Changed sink populates missing kinds,
  repeated same/fully-cached/unchanged sink does no unnecessary
  cache insertion. Remove both caches and requery leaves original
  numeric results invariant.
- Additional synthetic VM/native controls test bounded deterministic
  local eviction, cross-source rejection, only-missing-kind sink
  rewarming, and nonzero mainnet genesis DAA base with exact current
  661/27 rules; synthetic metadata is not current mainnet admission.

VM3/3; native4/4; check/lint0; three external compile privacy denials
(private map mutation, trace literal creation, report mutation). Source
and prior/staged method pins retained. Exact fixture re-generates into
scratch from existing original public source; no opaque checked-in
fixture, binaries, large store, physical deletion, network or live
state writes.

```
RUSTC=/path/to/rustc python3 run_reference.py --keep /tmp/sampled-cache-reference
BLOOD=/path/to/blood python3 run_blood.py --engine vm
BLOOD=/path/to/blood python3 run_blood.py --engine native --fixture /tmp/sampled-cache-reference/fixture.bin
BLOOD=/path/to/blood python3 run_blood.py --engine privacy
```

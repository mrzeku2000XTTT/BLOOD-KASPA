# Original consensus cache memory budget and eviction policy

Pure consensus-independent resource-management port. Pinned Rusty Kaspa
v2.3.0 commit `2607c4629fe3eddad4e957247c6955358fc96e04`, Blood0.0.22.
No numerical retarget, consensus status, current state, live peers,
networking, real system entropy, database writes or pruning deletion.

The exact original cache resource policy was not in the previous
sampled-window service (that service used a bounded deterministic FIFO
cache). This separate package ports original policy decisions and adds a
thin integration with the prior sampled source/book and actual
membership logic. No second window or target implementation.

## Policy arithmetic

Exact original
[`CachePolicyBuilder`](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/consensus/cache_policy_builder.rs),
[`ConsensusStorage` window builders](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/consensus/storage.rs)
and
[`Cache` methods](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/database/src/cache.rs).

- `build`: original optional count/byte bounds, units/bytes/count,
  minimum count and downscaling (unlimited sentinel remains unchanged),
  exact integer memory budget truncation. Noise is draw from [0,16)
  times1 item or512 bytes, added after bound/minimum; zero receives
  neither noise nor draw. Tracked bytes disallows max-items. Count
  mode min-items overrides bounded count before noise. Checked
  overflow/bad divisor/missing limits refuse rather than upstream
  assertion/panic. Explicit None represents original usize::MAX.
- `window_budget`: exact original storage expressions and pinned
  64-bit SortableBlock size56 (32-byte digest, 24-byte work, alignment8).
  Separate scaled 200,000,000-byte budgets for difficulty and median
  window caches. ram_scale valid 0.1…10.0, original float cast floors
  valid positive scaled values. Original default preferred window
  cache count2000, current 661 DAA and 27 PMT gives approximate
  units37016/1512 bytes. Budgets are approximations, not measured Blood
  heap memory. With ram_scale0.1 base counts540 and2000; noise0..15
  yields540..555 and2000..2015. With scale1.0 both base2000, noise may
  exceed nominal count by15. A zero bound stays disabled. No claim
  that Blood's actual heap struct has Rust's layout or allocation cost.
- `transition`: exact single-operation insert, update-existing,
  remove, clear. State is private and transition is returned as a
  new pure value, so missing or invalid draw cannot publish partial
  decisions. Explicit indexes, ranges and consumption returned;
  caller must provide unbiased random draws for production. Tests
  supply exact deterministic draws only, no modulo reduction or
  invented random distribution.
- Count cache, when full, swap-removes a random existing index
  **before** testing whether the incoming key is present; this means
  a full replacement may leave the cache one entry underfull.
  In-place replacement itself preserves existing position.
- Tracked insert adds new weight before subtracting the replaced
  weight, then repeatedly swap-removes a random index while size
  exceeds max and count exceeds min-items (newly inserted item may
  be evicted). Update-existing changes the tracked aggregate and
  applies same eviction rule; absent update never inserts. Minimum
  count can legitimately exceed size budget. Remove swaps last
  index to removed position, subtracts exact tracked weight; clear
  resets. Original outer max-size0 disables all mutations even
  when tracked min-items >0. Actual cache key order, weights,
  tracked size, victims, removal, draw ranges match.
- Pure planner active capacity capped at approximately 256 entries;
  larger mathematically valid upstream policy remains computable
  but active allocation >256 returns ResourceLimit. Draws capped512.
  A tracked insertion at the local cap is conservatively refused
  before an eventual potential eviction, explicitly an extra guard.
  No actual memory reclamation, concurrent lock/cache policy,
  statistical randomness, actual RocksDB, or performance benchmark.

## Existing sampled window Book integration

`window_link.blood` compiled as an additive overlay in previous
sampled-window-cache-service, leveraging unchanged private existing
sampled source, Book, internal derivation and cache payload storage.
Each PolicyBank binds that exact immutable source pin and separate
DAA/PMT bank, exact count policy and ordered policy roster; verifies
payload roster matches first/last. No duplicate stored window or
alternate authority. Original Count victim planner decides
which owner to remove from appropriate existing bank before saving
fresh internally derived membership. Missing draw or stale
book/state linkage refuses with original states unchanged. Same
owner replacement and per-bank invalidation preserve original
independent bank semantics. Explicit prior Book limit ≤128;
actual default policy 2000+ remains reported arithmetic only and
cannot be allocated in this scope. Count0 disables bank insertion.
Tracked generic planner is not used for original untracked block
window caches. No raw entry minting, actual consensus status or
current state authority.

Native integration opens exact existing independently derived
321 original Custom450 header metadata fixture; controlled original
preferred count2 and noise0. DAA313,316 and PMT316 populated;
new DAA320 missing draw at full leaves both books unchanged;
draw0 evicts DAA313, preserves separate PMT316, existing parent DAA316
hit gives exact 505267398 bits; full replacement of DAA320 with
draw0 removes DAA316 and leaves one entry, exactly original Count
semantics. Next DAA320 has 25 cold probes, identical roster and bits;
PMT320 still reuses original cached PMT316. Both-bank pruning cache
invalidation affects only entries. Stale payload change is rejected.
Original archival context is skip-PoW and never live/current.

## Actual compiled differential

Compile original CachePolicyBuilder, CachePolicy/Inner/Cache method
bodies and exact original storage builder expressions, using source
extraction with original imports omitted. Semantic adapters provide
bounded insertion-order IndexMap behavior (swap-remove preserves
upstream ordering semantics), std local deterministic lock wrapper,
memory weights and controlled random tape (extra static key bound
only for adapter logging). No replacement of original formulas/branch
code or actual database runtime. Original compiled execution matches
independent Python across **61/61** checks: 16 policy builder cases,
9 window-budget cases, 36 actual cache operation transitions.
Exact output digest
`7b621e9f2d1d0cd998806cdeb517ff9c83909a0b6e490373a00dd3df14d6f182`.
VM14/14 native14/14, plus separate actual sampled source integration
native1/1, check/lint0 and three external compile privacy denials.
Additional strict missing draw/range/overflow/bound controls.
No source binary or opaque fixture included.

Reproduce (existing prior header-only fixture generator emits scratch):
```
RUSTC=/path/to/rustc python3 run_reference.py
BLOOD=/path/to/blood python3 run_blood.py --engine vm
BLOOD=/path/to/blood python3 run_blood.py --engine native
BLOOD=/path/to/blood python3 run_blood.py --engine privacy
python3 ../sampled-window-cache-service/fixture.py --stage /tmp/sample-fixture
BLOOD=/path/to/blood python3 run_link.py --fixture /tmp/sample-fixture/fixture.bin
```

Policy math is entirely consensus-independent. Correct eviction changes
which verified predecessor data needs recomputing, not consensus
validation outcomes. Real ordinary current predecessor/pruning
authority, source extensions, authenticated store access, and
resource-accurate concurrency remain separate production work.

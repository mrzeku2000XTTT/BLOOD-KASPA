# Consensus cache policy (native Blood)

Reusable Blood implementation of the pinned Rusty Kaspa **v2.3.0** performance
configuration and cache-capacity rules. This is production library logic for
choosing cache policy values, not a report-only CLI or an actual cache/DB
allocator. It neither starts the daemon nor affects consensus/current state.

## API

* `default_perf` supplies the original four default cache quantities and both
  zero (system-default) worker-pool thread counts. `adjust_perf` implements
  `PerfParams::adjust_to_consensus_params`: multiply the block-data baseline by
  BPS clamped to 1–10 while preserving every other field. `network_limits`
  obtains the actual pinned default profile from existing Blood
  `consensus-params-activation` (including current pruning/finality/window
  settings; all four official profiles now use 10 BPS).
* `builder`, `bytes_budget`, `max_items`, `min_items`, `unit_bytes`, `count`,
  `tracked_units`, `tracked_bytes`, `downscale`, `build` construct and project
  the original policy. The `u64::MAX` upper-bound sentinel means unspecified;
  finite upper bounds shift by levels 0–63, and downscaling by >=64 yields
  zero; lower bound and unit estimate are unchanged. Count-mode applies the
  max of the bounded count and lower bound; tracked modes preserve independent
  max-size and min-items. Bytes mode adds nonzero size noise in 512-byte
  increments; counts/units/minima use one-unit increments. Zero receives no
  noise. `build_rng` consumes caller-owned Blood RNG draws only when the
  original noisy quantity is nonzero. `build` accepts explicit `Draws` in 0–15
  for reproducible differential. The caller must provide independent random
  draws for a non-predictable actual cache policy; no process-global entropy
  initialization is done here. Invalid original panic conditions, overflow
  and unsupported inputs return typed errors, not wrap or allocate.
* `storage_plan(limits,perf,ram_scale,layout,draws)` and `network_plan` derive
  all **25** policy builds actually performed by the original
  `ConsensusStorage::new`, in original call order. The plan includes distinct
  builds from reused builders, tracked sizes, header/body/UTXO, reachability,
  GHOSTDAG, difficulty/PMT, selected chain, acceptance, and KIP-21 metadata.
  It also includes SMT branch/lane capacities (500,000/100,000 scaled),
  pruning-plus-finality upper bound and 2×proof-M minimum. `network_plan`
  applies the BPS adjustment first. Explicit RAM scale must be finite 0.1–10;
  all arithmetic bounds checked. Exactly 25 independently provided `Draws`
  pairs correspond to the 25 original build calls.

`Layout` is **explicit** because a Blood cache implementation is not Rust's
ABI; seven sizes correspond to `size_of` terms in the original constructor.
The verified fixtures use three documented model layouts, not measurements of
actual Rust struct layout, allocator overhead, or Blood memory usage. Provide
accurate allocation/estimation data for the eventual cache backend; this
package does not imply a particular RSS budget or perform allocation. It also
does not port random eviction, cache locking, reference counting, Rayon pool
execution, or parameter overrides/live authority.

## Exact original differential

`reference.py` independently extracts and compiles the **complete original**
`CachePolicyBuilder`, `PerfParams`, pinned `Bps` methods and relevant `Params`
accessors, and the actual budget/builder block and 25 build expressions from
`ConsensusStorage::new`. The script separately verifies original network
parameter definitions, exact build order, SMT constants, and original cache
policy/memory-mode enums. The adapter substitutes explicit layout fields for
original `size_of` expressions, minimal typed `Params` data for the rest of
consensus, controlled random draws for `rand::thread_rng`, and collects final
policies in place of real store allocation. All original arithmetic and
builder methods are compiled unchanged. No Cargo fetch, DB, daemon or network
is required. The native reference provides **27 plans ×25 policies =675**
results (15 fixed-network profiles and 12 modeled alternative rate/depth
inputs) plus **84** builder cases, with varied RAM scales, noise draws,
downscale shifts, limits and unit sizes. The generated Blood differential
asserts all fields and ordered names. Four additional tests check invalid
bounds, overflow, zero, current fixed limits, and RNG consumption.

Reproduce from a source checkout with isolated Blood 0.0.22 and Rust 1.85.1
already available, native clang-19 configured, and a new scratch directory:

```
python3 verify.py --blood /path/to/blood --rustc /path/to/rustc \
  --scratch /path/to/new/scratch --receipt /path/to/receipt.json
```

The runner checks the exact source/staged fingerprints, regenerates and
compares reference outputs, runs Blood check/lint and VM/native tests, then
attempts two external private-builder bypasses and verifies denial. No raw
capture, executable or cache artifact is distributed.

Pinned sources (commit `2607c4629fe3eddad4e957247c6955358fc96e04`):

- `consensus/core/src/config/constants.rs::perf`, `config/mod.rs::ConfigBuilder`
- `consensus/core/src/config/params.rs` and `bps.rs`
- `consensus/src/consensus/cache_policy_builder.rs` and `storage.rs::ConsensusStorage::new`
- `database/src/cache.rs::CachePolicy`, `utils/src/mem_size.rs::MemMode`

These are capacity-plan parity checks, not current chain authority, live
consensus testing, daemon readiness or claims that Blood is faster than Rust.

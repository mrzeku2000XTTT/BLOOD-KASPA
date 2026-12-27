# Native generation-pinned decoded UTXO-diff cache

Small synthetic isolated storage lab. Connects the existing exact
versioned UTXO diff migration and physical whole-column range clear
to one actual in-process Blood decoded logical cache. No new store
format, no raw DB, no network or current-state authority. No claim
of production throughput or Rust cache eviction-policy parity.

## Original source comparison

Original Rusty Kaspa v2.3.0 commit
2607c4629fe3eddad4e957247c6955358fc96e04. Exact pinned original
DbKey, BatchDbWriter and 13 unchanged method bodies from
database/src/access.rs and database/src/cache.rs compiled with
Rust 1.85.1. Tiny std-only adapters replace the actual lock/inner map,
ordered physical database iterator, value codec and recording batch.
Eight measured original method traces: legacy read converts to
live data and cache hit bypasses a subsequent decode/scan; logical
delete removes cache entry then queues current/legacy deletes;
prefix clear removes entire cache and tracked size before queuing
range; original write inserts cache before queued physical put;
disabled cache stores nothing; unknown suffix refuses. An intentional
synthetic interleaving reads physical data between queue and commit,
showing why a native durable cache needs explicit generation binding.
This is **not a claim of a concurrency bug in original production
Kaspa**; its actual locking/transaction invariants are outside the
adapter. No Rust runtime in the Blood implementation.

The earlier column-clear source package was frozen before a Rust
compiler was available. Supplemental recompiled original range
adapter now succeeded (exact recorded bounds 19→1a, one cache clear).
CLEAR-REFERENCE-RECEIPT.json captures that independent verification
without rewriting its original frozen receipt.

## Native cache contract

CacheReader is an opaque handle to existing private canonical
diff-column-lab-* directory, original nofollow cp/WAL file identity
and exact expected generation. Bounded 0…16 entries; 0 disables
cache, FIFO when full. Cached value is actual decoded live Diff plus
exact original physical row key/value hash/layout and canonical current
encoded digest. On an uncached read, existing strict key classifier and
actual previous UTXO-diff codec decode and verify; unknown version,
duplicate layouts, malformed value and absent row never enter cache.
Legacy read does not rewrite physical bytes. On cache hit, the live
decoded value and canonical digest are reused without a second value
decode. **Every hit still reopens and verifies complete disk
checkpoint/WAL and exact generation before and after**; this is a
safe integration and not a claim of DB-read-performance optimization.

Wrong caller expected pin is rejected without poisoning a valid newer
session. Actual external generation drift, wrong file identity,
incomplete/corrupt WAL poisons the handle and invalidates all cached
values. It refuses even warmed entries, requiring explicit new bind
to exact complete independently expected generation. No silent switch.
No result from an incomplete tail, even if prior prefix can be inspected
by the older diagnostic status command.

Internal same-session explicit legacy migration invokes actual existing
immutable typed plan and real durable append. Invalid preflight
doesn't return queued/partial data. After exact committed successor
reopen, it invalidates affected logical entries; only untouched cached
entries whose exact physical bytes and known version rows are proven
unchanged are rebound to the new generation. Target entry must be
decoded anew (legacy→current despite same logical digest). Full
prefix-clear calls existing column_prepare, column_clear_disk and
actual WAL stage; explicit plan and generation pins required. All cache
entries invalidated after exact committed successor. Uncertain write
poisons instead of exposing a speculative cache. No widening the
previous range scope or admitting a future version for read.

Cache is private bounded single-process state, with the previous
serialized private directory and trusted path assumptions. Before and
after read checks use actual previous path canonicalization, file
identity and nofollow guard. Not a multiprocess lock, atomic
memory+disk crash transaction, unbounded cache or adversarial pathname
security proof. Separate processes in tests are serialized at a
controlled marker; not real concurrent writer safety.

## Native entry

Existing prior CLI plus additional command:

    cache-lab cache-session /private/diff-column-lab-test BASE_PIN CAPACITY /private/script.txt

Bounded strict ASCII script, final LF, at most 32 requests, no-follow
file read. Commands:
 
    get EXPECTED_GENERATION HASH32
    bind NEW_EXPECTED_GENERATION
    migrate BEFORE_GENERATION AFTER_GENERATION HASH32 [HASH32 ...]
    clear BEFORE_GENERATION AFTER_GENERATION RANGE_PLAN_PIN --offline-diff-column-purge

All digest arguments exact lowercase hex. Output from a valid read is
machine JSON (generation, hash, canonical current and original physical
digests, layout 0 legacy/1 current, add/remove counts, cache hit flag and
entry count). No raw value contents. Mutations use previous exact
digest and explicit lab constraints; prior read-only plan/clear CLI
obtains the corresponding pins. Wrong expected generation, missing
or malformed rows, invalid layout and incomplete WAL get typed errors.
Clear explicitly requires same prior offline-only flag. Test-only
optional --test-hold plus hold script line pauses the live reader with
warm cache until its supervisor closes stdin; allows serialized
external writer or instrumented stable write/kill experiment.

## Actual verification

Pure native plus VM 8/8 (7 inherited, 1 new), check and no lint findings.
One positive external typed API and two private field compiler denials.
13 exact original access/cache methods compiled, eight independent
expected traces. Actual 10 ordinary native program invocations plus
one real SIGKILL. Six cache-session suites yielded 49 exact lines,
7 cache hits, 11 verified misses, 18 typed refusals, and an additional
explicit missing clear flag refusal. Small public prior exact outer
legacy/current diff vectors reused with malformed, unknown and ambiguous
synthetic rows. No large archive replay.

Successful internal migration invalidated one warmed entry and
retained one exact unrelated entry; target decoded from new current
layout with unchanged logical digest, unaffected entry remained an
actual cache hit. Full clear invalidated two warmed entries. Fresh
same process cache misses absence. Cross-generation caller pin refusal,
malformed/unknown/dual layout and wrong migration successor controls.
Independent actual native external migration and external prefix clear
while warm process held; same process stale read refused and explicit
bind new generation succeeded only cold. One actual native prefix
clear killed after first stable sync while warm process held, leaves
incomplete tail; cache refuses it and remains poisoned; previous exact
explicit reconciliation restored original after process exit.
Independent complete checkpoint and WAL bytes match old/new exactly
for all tests; original seed remains unchanged. Prior real source
codec verified original byte layout; all live database data synthetic.
Native process test only, no hardware power loss/current authority.

## Reproduce

    BLOOD=/verified/blood RUSTC=/local/rustc ./verify.sh BLOOD_PORT PRIOR_DURABLE_MIGRATION PRIOR_COLUMN_CLEAR RUST_REFERENCE NEW_SCRATCH

Requires verified Blood0.0.22 and local Rust1.85.1 compatible toolchain
with native LLVM/Clang19, Python3 and Linux user/network/PID namespaces.
Source-only exact prior manifests and 37 staged Blood source hashes in
normal and instrumented builds. Fresh private compiler databases.
All runtime native files generated only in supplied new scratch.
Never run against real node/production database. No public peer,
funds, signatures, mining, current synchronization or GitHub mutation.

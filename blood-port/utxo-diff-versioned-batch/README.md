# Versioned UTXO diff immutable byte batch and inverse

This distinct Blood package composes the already verified versioned
UTXO-diff key policy and outer UTXO-diff value codec to model a bounded
immutable physical-key/value batch. It is an offline synthetic image
model, not RocksDB, a durable writer, cache, active UTXO set, consensus
authority, real migration, or current state admission.

Pinned Rusty Kaspa v2.3.0 commit
2607c4629fe3eddad4e957247c6955358fc96e04:

- consensus/src/model/stores/utxo_diffs.rs::DbUtxoDiffsStore
  insert_batch and delete_batch call the version-aware CachedDbAccess.
- database/src/access.rs::has, write, delete, build_write_key,
  delete_both_layouts: any matching versioned row blocks insert,
  serialize then cache insert before queueing write; remove cached key
  then delete current and legacy exact physical keys.
- database/src/writer.rs::BatchDbWriter::put/delete: enqueue in existing
  WriteBatch; no physical DB write while queueing.
- database/src/key.rs and registry: prefix 25, raw hash32, current
  suffix 1, legacy key has no suffix.

Important original behavior proved by compiled methods:
delete_batch queued for existing legacy removes cache and appends two
deletions, but following insert_batch of that same hash still queries
the unchanged physical DB and returns HashAlreadyExists. No automatic
UTXO-diff value rewrite occurs on ordinary legacy read. Pending
duplicate insert is refused by the cache even while physical DB remains
unchanged. A delete of an absent hash followed by insert is allowed
upstream. The new immutable planner deliberately requires distinct
logical hashes per request batch; repeated logical hash requests
including delete+insert are refused. This prevents exposing partially
approved ordered writes after an error.

## API and exact byte flow

image(revision, rows) builds an opaque bounded canonical diagnostic image
from public supplied physical key/value bytes. Rows are sorted
lexicographically by exact physical key, duplicates refused. Bounds:
64 rows, max physical key 256 bytes, max each value 4 MiB (outer codec
cap), aggregate physical rows including lengths ≤8 MiB; at most 16
distinct logical requests per batch. These are lab resource limits, not
Kaspa consensus limits. Receipt hashes use domains KBDIFROW and KBDIFGEN;
they are **not** chain UTXO commitments, authenticated disk state, or
current authority.

read_diff(image, hash32) dispatches via the previous strict versioned-key
classifier, binds exact physical row bytes, and calls the actual prior
explicit legacy/current outer codec. Legacy read is lazy; no migration
or image change occurs.

prepare(base, requests) returns a sealed Plan or refuses the entire
request list:

- kind0 Insert: previous version-aware insert_key must allow the logical
  hash; actual previous outer codec emits canonical current bytes.
- kind1 Delete: emit the original current-key then legacy-key delete,
  even for absent rows. Unknown other suffixes are not deleted.
- kind2 Migrate: must be exactly one valid **legacy** row, no current,
  duplicate, malformed or unknown overlapping version. Explicit legacy
  value decode and previous migrate_to_current produce canonical
  current bytes with all legacy covenants None. Stage original exact
  lower-level order: delete current key (absent/no-op), delete legacy
  key, put current canonical value. This is a **new explicit atomic
  Blood byte-plan**, not a claim the upstream high-level same-batch
  delete_batch+insert_batch already authorizes that migration.

All requests are simulated in a private vector; malformed/unknown
migration or a later failed insert never exposes a partially accepted
Plan. The inverse records original exact previous value bytes, not a
re-encoding that could lose original arbitrary HashMap row ordering.
Order is reversed for inverse application. A no-op delete contributes
no inverse write.

commit(base, plan, optional_fail_after) requires exact base generation
and content; applies all ordered operations to a private immutable
copy; validates expected successor generation and content; returns
a new Image only if successful. The fixture interruption parameter
0..ops.len() simulates failure before any private step, after each
private step, or after all private steps before publication. No partial
image is returned. rollback(after, plan, optional_fail_after) requires
the exact expected forward successor; applies inverse privately;
restores original exact content but advances generation again. That
prevents equal-content ABA and replay of stale earlier Plan. This is
pure value-level atomic simulation, **not** physical atomicity, process
crash recovery, locking, WAL or power-loss durability.

## Original differential evidence

generate.py pins exact original source files and previous frozen package
manifests/Entry source and verifies every previous package hash.
It extracts original unchanged DbKey layout methods, CachedDbAccess
has/write/delete/build_write_key/delete_both_layouts,
DbUtxoDiffsStore insert_batch/delete_batch, DbWriter trait and actual
BatchDbWriter methods. Rust 1.85.1 compiles these bodies with std-only
BTreeMap, in-memory cache/queue and adapter that returns the previously
encoded exact fixture value bytes instead of actual bincode serialization.
Eleven original queue traces match independent Python, including
precommit physical bytes, cache keys, ordered writes/deletes, refused
operations and synthetic post-queue image. Two cases explicitly compare
direct lower-level BatchDbWriter key/value sequence for the new
migration plan; they do not imply upstream high-level migration exists.

Six Blood positive immutable cases compose the **unchanged** key and
outer codec packages: current insert, legacy delete, dual delete
preserving unknown suffix, explicit migration, mixed three distinct
requests and absent delete/empty-diff insert. Every forward and inverse
operation byte, base/next content and generation digest, exact restored
byte image, and advancing rollback generation match the independent
Python model. 41 private interruption boundaries (forward/inverse
before/after each step), stale/ABA, duplicate/unknown/malformed,
lazy read, shape and old-image invariants are verified. No actual
physical storage, bincode crate, daemon cache, real network, current
acceptance or real UTXO/consensus updates were performed. Original
failure traces merely expose queue/cache order in the adapter;
production atomic persistence and safe cache publication remain
separate work.

## Reproduce

Use verified Blood 0.0.22 with working native compilation toolchain and
local Rust compiler. Run BLOOD=/path/blood RUSTC=/path/rustc
./test.sh NEW_SCRATCH. Strict source pins, original extraction, independent
fixture regeneration, staged source pins, check/lint, nine VM and nine
native tests and four external compiler privacy denials. The package
is cap-free and the full input is source-only synthetic public data and
already emitted exact original value fixture bytes.

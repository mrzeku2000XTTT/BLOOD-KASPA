# Sharded, generation-atomic archival UTXO persistence

Blood 0.0.22 package `kaspa_archive_sharded_state`, namespace
`kaspa.archive_shards`. This is the next bounded storage layer for the
private Rusty Kaspa v2.3.0 Blood port. The actual original fixture is the
pinned Go-origin Custom450 Devnet archive
`testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz`,
SHA-256
`b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`.
It is not a live network, full consensus, a production database, or a
new wallet. The archive is public test data with PoW skipped by its
upstream test settings.

## What is different

The earlier `archive-persistent-chain-index` stores a single active
physical image, which cannot contain more than 256 records. This module
partitions the exact key/value records into 16 deterministic physical
shards using the high nibble of the first byte of the transaction ID.
Each existing `kaspa.persist.Snapshot` remains bounded to 256 rows and
1 MiB, and each existing native WAL frame remains bounded to 128 changed
rows per side per shard. The total 4,096-row ceiling is conditional on
the key distribution; case of overfull one shard fails closed rather than
silently dropping data. There is no UTXO-record copying into a fake
empty global state, and no dependency on the earlier 1,024-row
`kaspa.utxostate.State` for the 1,073-row snapshot.

Canonical physical records retain original DB outpoint key prefix 27,
compressed LE output index, and exact current serialized `UtxoEntry`
including optional covenant field. Each opaque `Witness` is exclusively
derived from a sealed prior native archive proof, not from a caller's
arbitrary rows/authority flag:

- `history(h,row)`: actual `archive-history-bridge.History` proof. All
  complete available 211–320 snapshots (and genesis) retain actual
  block ID, UTXO commitment, sequence commitment, full state rows.
- `large(b,header)`: actual `historical_large.Bound` for row644/645.
  Verify the canonical header hash and UTXO commitment before taking its
  sequence commitment; independently rebuild the original full root
  from all rows. No arbitrary large checkpoint or cross-scope move.

Physical rows sort by complete compressed key; duplicate keys, malformed
values, excess partition/bytes, and original header-root mismatch fail
before disk I/O. Plans derive exact remove/add per physical partition,
including changed accepting DAA on an existing outpoint as remove+add.
The global MuHash is checked both forward from old and backward from
new against independently rebuilt endpoint roots. The exact existing
`kaspa.journal.encode_frame/replay` is used for each shard and reconstructed
result must equal its canonical target snapshot at the new revision.

## Durable generation format and ordering

Given a private, single-writer file-prefix path `X` inside an existing
trusted directory, filenames are `X-shard-<SHA256>`,
`X-manifest-<SHA256>`, and `X-active.manifest`. Names contain only
generated lower-case hexadecimal digests. Files are read with the
runtime's bounded no-follow regular-file read.

Each immutable shard object (`KBBREDO1`) is a 16-byte length header,
previous canonical physical image and existing WAL header plus one
complete redo frame (generation zero has no frame). Each fixed
801-byte manifest (`KBBSH001`) binds:

- exact local revision, archive-authority scope, original row, ID, root,
  sequence, total row count, previous manifest digest (zero for initial);
- exactly 16 ordered descriptors of row count, SHA-256 object digest
  and bounded byte length;
- SHA-256 of the 769 preceding manifest bytes.

Every shard object and immutable manifest are complete and read back
before the one stable atomic replacement of the global active manifest.
Each uses actual Blood `std.sys.Fs.write_durable(..., Stable)`. Reusing
an object verifies exact existing bytes and performs another stable
byte-identical publication, so a previous uncertain flush is not assumed
durable. A wrong existing object refuses activation; no auto-repair or
overwrite. Partial or complete orphan staging cannot become active
without replacing the pointer. On reopen, the active manifest must
match its immutable copy; the previous manifest digest/revision and
each prior shard's recovered image must exactly match the current
redo base. All active objects' bounded digests, WAL replay, revision,
row counts and final physical images are matched against the freshly
authenticated expected complete witness. Missing or corrupt active
objects never silently fall back.

`initial/initialize` create generation zero; `prepare/commit` plan and
activate a new revision with exact prior manifest bytes as compare guard;
`reopen` verifies one current and immediate prior generation;
`marker`, `active_digest`, `lookup` expose actual decoded replayed
physical values. Stale or divergent pointer refuses. Exact successful
retry is idempotent. No auto cleanup of orphan objects. A write failure
after an atomic replacement is reported as uncertain, requiring readback.

## Actual independent fixture oracle

`generate.py` reconstructs expected physical bytes using Python's
standalone LE, CRC32 and SHA-256, current key/value encoding, and
original already independently verified archive receipts. It
authenticates the source archive SHA, computes canonical original
header hash/root/sequence from pinned raw header preimages, partitions
and sorts complete exact rows, independently builds every physical
image, WAL frame and manifest. Its checked-in `oracle.json` and
`oracle.blood` fix all ten manifest and 160 shard image SHA-256 values,
all distributions, totals and net change sizes. Run `python generate.py`
to regenerate the byte receipts.

Native test paths:

- Full original replay 1–320 through the actual sealed
  `archive_history.open`, then actual archival endpoint moves
  314→316→318→320→316→320. 316/318 are distinct original sibling
  markers with identical full root and no UTXO changes; row320 reaches
  **422 rows**, largest shard 43. Stage subsets and complete immutable
  generation before activation; old pointer remains verifiably readable.
  Verify idempotent retry, exact real outpoint query from disk, corrupt
  unactivated object refusing commit while active remains intact, and
  corrupt active object refusing reopen.
- Actual source row644→645 (4 accepted original ordinary signatures,
  total nonzero storage mass 8, compute 8144, transient 5056), complete
  **1,067→1,073→1,067→1,073 rows**, largest shard 80. Fresh original
  header/complete rooted rows create the reopen witness. Final original
  root `ede2b44a1fae5406507d664fe190b4ad0dbdb71017b6df3726de5952aaf8d910`.
- VM: bounded manifest/redo codecs and same-key metadata change in a
  physical shard, malformed manifest/short object rejection, 16 sampled
  strict-prefix cuts, duplicate/bad root/overfull partition refusal.
  Full inverse MuHash and archival proof tests run native rather than
  claiming VM completeness.

`./test.sh vm` / `./test.sh native` stages only immutable prior sources
and actual fixture functions (namespace/manifest alias normalization
only), checks types and lint, and executes the pinned Blood compiler.
Use a dedicated workspace TMPDIR. All prior packages are unchanged.

## Explicit limitations

This is a bounded experimental single-writer, single-process local
storage format. Existing `write_durable(Stable)` runtime behavior and
crash-cut tests do not constitute proof of arbitrary hardware, power
loss, concurrent writers, symlink-ancestor/hostile directory behavior,
or a production filesystem. An attacker controlling all disk bytes is
outside the threat model; SHA and CRC are not signatures, and the
authoritative current witness is required on every reopen. The previous
generation is checked for exact physical replay continuity, not
reauthenticated with a second independent consensus witness on every
read. No independent chain-tip election, no RocksDB compatibility, no
live database import, no IBD/network, no real wallet keys/funds, no
publication, no general multi-generation garbage collection, no
automatic corrupted-pointer fallback. Authenticated 6820-row later
archive snapshots will require a larger/dynamically partitioned index,
not a claim that this fixed 4096-row module already supports them.

## Fresh public checkout

Restore the independently verified compressed reference fixtures before
regenerating or staging these tests:

```sh
python3 blood-port/historical-transaction-replay-later/materialize.py
python3 blood-port/historical-large-state-replay/materialize.py
```

These source-only checkpoints contain public archival data; existing
matching materialized files are preserved.

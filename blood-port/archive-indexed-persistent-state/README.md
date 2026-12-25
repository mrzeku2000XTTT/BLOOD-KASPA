# Copy-on-write 64-prefix archival UTXO persistence

Blood 0.0.22 package `kaspa_archive_indexed_persistent_state`, namespace
`kaspa.archive_indexed_disk`. This is the next storage milestone in the
private pinned Rusty Kaspa v2.3.0 rewrite. Original public Go-origin
Custom450 Devnet archive shipped with upstream test data:
`testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz`
SHA256
`b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`.
The upstream archive test explicitly skips PoW, not a live mainnet/TN10
consensus source.

The earlier `archive-sharded-state` proved 422- and 1,073-row archival
states with 16 shards and rewrote every shard per revision. This package
eliminates that physical rewrite, supports the indexed actual **6,820-row**
state, and restores the native indexed state from actual disk bytes.

## Architecture

- Reuse the existing `historical-indexed-state-replay` native BTreeMap
  UTXO index, pinned physical UTXO key/value codec, bounded physical
  snapshots, and native redo journal. No substitute storage or generated
  signatures. The indexed module proves the original 4994→4996→5000
  contextual transaction checks, canonical signature and exact roots.
- Private `Witness` can be built only from a sealed
  `kaspa.historical_indexed.Bound` for row4994,4996,5000. `bind` verifies the
  canonical header hash and takes original declared UTXO and sequence
  commitments; all exact rows independently rebuild that original
  MuHash. No manual boolean authority or untrusted arbitrary snapshot.
- Partition by high six bits of the transaction-ID first byte. 64
  partitions preserve compressed key 27+ID+short LE output index and
  exact current consensus `UtxoEntry`. Per physical shard <=256 records
  and <=1 MiB; global bound <=8,192 rows and existing native BTreeMap's
  payload limit; skew can fail closed. Existing WAL allows <=128
  insertions/removals per side per updated shard; no automatic split.
- Compute exact keyed net diff by a *linear merge* of sorted physical
  rows, not all-pairs lookup. Same outpoint with changed exact value is
  remove+add. Each changed shard writes one exact existing WAL frame
  with canonical target image. Global incremental MuHash update forward
  and backward is compared to independently rebuilt endpoint roots.
- Global revision increments on every authorized move. Each shard has
  a separate local revision incremented **only when its own rows
  change**. Unchanged shards retain the identical content-addressed
  object descriptor with no physical write. Redo objects contain
  one immutable base and one exact native journal frame (or zero
  frames at local revision zero).

## Global atomic activation and restart

For a caller-provided private file-prefix `X` in an existing trusted
single-writer directory, names are `X-shard-<SHA256>`,
`X-manifest-<SHA256>`, and `X-active.manifest`.

Fixed 3,136-byte manifest `KBBIDX64` binds global revision, original
block ordinal and hash, original UTXO root, original sequence
commitment, global row count, previous manifest digest, and 64
ordered descriptors (local revision, row count, SHA-256 shard-object
digest, bounded length). A trailing SHA-256 covers the header and
descriptors. A shard object `KBBREDO1` holds a bounded canonical old
physical image and native WAL bytes. Its digest binds the exact
journal payload, not just the resulting root.

Every changed shard object and immutable manifest is written using
Blood `std.sys.Fs.write_durable(..., Stable)` and exact readback.
Identical previously staged objects can safely be re-stabilized;
unexpected existing bytes refuse. Unchanged already active objects
are only checked/read, never rewritten. The mutable active manifest
is atomically replaced **last**, after complete verification of all
64 target images. The previous immutable manifest is checked on
reopen; for each changed descriptor, the new redo base must match
the previous object's exact recovered physical image and local
revision+1. Reused descriptors are identical. All active rows and
values must exactly equal the sealed canonical expected witness.
Corrupt/missing active or predecessor evidence fails closed; there
is no automatic fallback to an earlier pointer.

Public API: `bind`, `initial` / `initialize`, `prepare` / `commit`,
`reopen`, `marker`, `lookup`, `restore_index`, `plan_changed`,
`plan_bytes`, `plan_digest`, `plan_image_digests`. Repeated exact commit
is idempotent; older divergent manifest is stale. `restore_index`
decodes every actual recovered physical record into typed UTXOs,
independently recomputes full MuHash, verifies count and uses the
existing native BTreeMap constructor. That result may be freshly
bound to the original canonical block. It does not return the
externally supplied witness's row vector.

## Actual archived proof and independent bytes

Native test starts at actual row4994 (6,814), verifies selected
source 4994→4996, then two actual accepted original row4996/4995
transactions at child5000 (fee 2, storage 0, compute 3248, transient
2112). It durably saves **4996→5000→4996→5000**, verifies original
signed consumed outpoint presence then absence then restoration, and
rebuilds exactly 6,820 records from reopened disk. Final original root
`d7df22329382de0efe38fe859c6837d8d1bcf34cfabad4fce9ebffc18bd77d36`.

`generate.py` independently verifies archive SHA and exact canonical
header preimage hash/root/sequence; uses Python LE, CRC32, SHA256 and
canonical transaction-ID/script/value receipt to derive every 64-shard
snapshot, existing native WAL frame and global manifest. The four
manifests and 256 exact after-image hashes in `oracle.json` and
`oracle.blood` match native output. Actual distribution max=143 rows,
five changed shards on every forward or inverse edge: [13,36,45,47,63].
59 unchanged shards are reused.

| Original row | Total rows | New shard objects | Staged bytes including immutable manifest |
| --- | ---: | ---: | ---: |
| 4996 initial | 6816 | 64 | 702528 |
| 5000 forward | 6820 | 5 | 148317 |
| 4996 inverse | 6816 | 5 | 147909 |
| 5000 forward | 6820 | 5 | 148317 |

Native tests exercise actual stable initial and subsequent partial/full
stages before activation, same-byte idempotent retry, stale-plan
refusal, reverted original spent outpoint, corrupt staged object
without active mutation, predecessor changed-shard corruption,
corrupt shared active-object refusal, exact disk-only typed reconstruction
and fresh canonical original row5000 rebinding. VM tests exercise
64-descriptor deterministic reuse, malformed/truncated objects, linear
same-key updates and concentrated partition overflow.

`./test.sh vm` and `./test.sh native` run actual pinned Blood, isolated
workspace and existing exact source-only fixtures. `./test.sh crash`
adds the controlled process-kill/restart harness (see verification).
Set the verified Blood toolchain and dedicated workspace TMPDIR;
source archive receipt and native fixtures can be restored from their
exact prior package materializer. No live system files are imported.

## Explicit limits

This is bounded offline fixture-specific experimental state persistence
and not a production database or independent network node. No live
peer, key, wallet operation, real funds, chain-tip election, TN10 proof
authority, state migration, disk-wide IBD or general snapshot import.
The current witness remains required to authenticate the whole
expected current state; previous immediate generation is physically
bound, not independently consensus-authenticated anew. No arbitrary
adversarial filesystem protection, multiwriter locking, hardware
power-cut guarantee, adaptive skew splitting, garbage collection or
full historical ancestry scan. The physical data remains bounded and
loaded into memory for the active view; lookup uses the requested shard
only, not a claim of a scalable on-disk B-tree beyond the demonstrated
capacity. No prior module changed.

For a fresh public checkout, first restore the exact compressed
indexed-replay fixtures with:

```sh
python3 blood-port/historical-indexed-state-replay/materialize.py
```

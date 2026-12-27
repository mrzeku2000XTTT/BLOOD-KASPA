# Durable versioned UTXO-diff whole-column range clear + cold audit

Blood0.0.22, pinned original Rusty Kaspa v2.3.0. Bounded **synthetic
private storage lab**, not a live database migration tool, current
authority or consensus operation. Distinct from per-logical-key
versioned migration: normal delete_both_layouts only removes exact
legacy/current known keys; original CachedDbAccess::delete_all
clears the whole physical column.

## Exact original reference and scope

Original database/src/access.rs::CachedDbAccess::delete_all clears
cache, obtains DbKey::prefix_only, derives rocksdb::PrefixRange
bounds, then issues writer.delete_range(from,to). Original
database/src/writer.rs::BatchDbWriter queues this exact range.
database/src/registry.rs selects UtxoDiffs = 25, matching prior
version-aware write key constructor and its suffix 1. This package
doesn't introduce another key layout: it calls actual previous
kaspa.versioned_keys.utxo_diffs_layout, write_key, prefix_len,
prefix_only and prefix_bounds, so the physical interval is
inclusive 19, exclusive 1a (hex).

Reference verifier checks exact v2.3.0 commit
2607c4629fe3eddad4e957247c6955358fc96e04 and SHA-256 of five pinned
original files. Re-extracts the unchanged DbKey, original delete_all
and existing writer trait/BatchDbWriter method bodies, verifies the
original range/cache call sequence. Independent raw-key oracle compares
the half-open interval to the exact prefix predicate. Optional local
RUSTC=/path/rustc compiles the extracted original methods against
small recording writer, mathematical PrefixRange and cache adapters.
**Rust compiler was not available in this run; original source was
checked and re-extracted, but the optional compiler harness was not
run.** No RocksDB library, actual tombstone/cache semantics or Rust DB
are claimed.

The existing isolated KBDIFDB1 format already validates accepted
physical UTXO-diff keys (33-byte legacy or 34-byte one-suffix keys)
and preserves unrelated permitted state column bytes. We intentionally
keep that exact schema and prior journal implementation unchanged.
The full range clears every **admitted** prefix25 physical key,
including legacy/current simultaneously, unknown one-byte version
suffixes, and opaque malformed/empty value bytes; it never invokes
value decoding. Original RocksDB's generic range can cover arbitrary
malformed keys/endpoints not admitted by this bounded local schema.
The independent raw reference includes adjacent prefix24/26 and
malformed-length keys, but those aren't stored natively here. No
general arbitrary range deletion or bucket-range operation is claimed.

## Typed and native entry point

Staged additive column.blood and column_cli.blood enter the
existing native durable versioned diff executable. This source package
pins exact previous source package and inherits the original
KBDIFDB1 checkpoint/WAL codecs, state-generation hash, and existing
seed, status, pinned export, checkpoint and explicit reconciliation
commands. New public functions:
- column_prepare(snapshot,before_pin) returns opaque ColumnPlan
  and report with the exact physical interval, before/after generations,
  revisions, removals/preserved counts and plan digest. The net removal
  batch is derived from exact recovered byte rows, not from a caller
  list or versioned decoder. Uses actual previous persist.stage;
  independent successor image and typed staged bytes must match.
- column_plan_disk(dir,before_pin) cold reopens the complete exact
  generation and produces the same report without writing.
- column_clear_disk(dir,before_pin,after_pin,plan_pin) reopens and
  recomputes exact plan, requires all three matching pins before calling
  the **existing** real journal's one stable append. Reopen confirms
  exact successor snapshot. Empty column clear uses an empty net batch
  and advances revision (no equal-content ABA or stale retry).
- column_page_disk(dir,pin,offset,limit) cold reopens complete
  recovered generation and scans only the exact physical interval in
  canonical byte order. Returns key bytes, value byte length and SHA
  (does not disclose raw value contents), count, exact generation,
  offset and optional next offset (limit 1…16). Rechecks exact same
  generation and image after scan. Incomplete tail and stale pins refuse,
  not interpret incomplete state as empty.
- Plan digest domain KBRNGPL1 + exact before generation (32) + exact
  successor generation (32) + fixed lower/upper byte 19 1a + LE u64
  removed count + LE u64 preserved count. Not authentication or current
  admission, and never authority from a hash alone.

New command usage (private **absolute canonical** directory named
diff-column-lab-*, already populated by the prior lab seed):

    column-lab column-page /private/diff-column-lab-test BASE_PIN 0 16
    column-lab column-clear-plan /private/diff-column-lab-test BASE_PIN
    column-lab column-clear /private/diff-column-lab-test BASE_PIN SUCCESSOR_PIN PLAN_PIN --offline-diff-column-purge

All pins canonical lowercase SHA hex. Plan and page are read-only JSON.
A valid clear is deliberately explicit, destructive only within the
synthetic lab; preserve externally pinned old witness before a clear.
No rollback after completed clear in the new API; previous checkpoint/
WAL recovery retains recorded evidence until explicit rotation. Do not
blind retry uncertain acknowledgements. Native CLI refuses absent
explicit clear flag. Current admission always false.

The new functions require an existing canonical directory (resolution
must exactly equal supplied path, no symlink/alias ancestors) with
the private lab basename. lstat requires real directory, regular cp
and WAL single-link files and distinct dev/inode identity. Recheck root/
leaf identities around every no-follow read and apply. Actual original
journal uses held no-follow descriptor. Existing generic serialized
writer/private trusted ancestor assumptions remain; no concurrent
adversarial race safety, robust production path confinement or hardware
power loss claim. New runtime limits inherit 64 physical rows, 1 MiB
checkpoint, 65,596-byte values, 64 WAL frames, prior journal limits.
The prior unmodified migration and recovery routes retain their own
documented path contract.

## Verification

Small generated synthetic fixture contains 6 diff rows: legacy and
current/unknown versions on same logical hash, legacy/unknown max hash,
malformed and empty opaque values. Five unrelated selected forward,
reverse, highest, virtual UTXO and singleton rows. 89 native calls:
36 successes, 53 expected refusals. Exact physical cp and complete
3,706-byte WAL independently recreated byte-for-byte from Python's
strict encoding/CRC, including all unrelated bytes. Fresh audits of
before/after and eventual no-op generation, exact export/checkpoint.
Wrong source/successor/plan, old generation, invalid page offset/limit,
missing explicit flag, wrong directory scope, symlink root/alias,
symlink and hardlink cp/WAL, missing and corrupt complete WAL all
refuse without writes. Seven incomplete prefixes block audit/clear
until explicit previously verified reconciliation with pinned exact
uncertain WAL digest; the fully written but unacknowledged last frame
reopens the successor and refuses stale retry.

**Eight actual SIGKILLs**, one after every real stable physical sector
write of a forward range-clear frame. Reuses previous probe stage's
real Fs.sync(...Stable) marker/wait; fresh uninstrumented processes
perform recovery. Not a device power-loss test. Original seed remains
exact. check and zero lint; 7/7 VM and native (5 inherited+2 new);
1 positive external typed API and 2 external/private compiler denials.
Deterministic staging normal and crash-probe verifies 34 exact Blood
source file hashes each. No large archive copy or historical replay.
Only synthetic byte/data artifact produced in isolated private test
directories, no user/live database.

Reproduce using local verified Blood0.0.22 / LLVM19:

    BLOOD=/verified/blood ./verify.sh /path/to/BLOOD-KASPA/blood-port /path/to/previous-utxo-diff-durable-migration /path/to/rusty-kaspa-v2.3.0 /private/new/scratch

RUSTC optional for compile of extracted original source adapters.
Linux user/network/PID namespace support and Python3 required.
Exact existing prior package pinned by manifest SHA; all compilation
scratch directories and database distinct. No GitHub write, network
peer, wallet, signing, mining, funds, current pruning or sync.

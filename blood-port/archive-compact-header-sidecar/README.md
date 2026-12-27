# Original CompactHeaderData field/key parity in a native durable archival sidecar

An additive source-only implementation of the missing **cold compact-
header record by original block ID** mechanism. The existing historical
block catalog stores broader custom metadata pages and existing archive
state store holds selected maps/UTXOs; this extends those ideas with the
original physical compact-header key and exact scalar value projection.
Uses already pinned archival original canonical header source, not any
new consensus, current state, network or competing full header store.

## Source and scope

Rusty Kaspa v2.3.0 exact commit 2607c4629fe3eddad4e957247c6955358fc96e04.
Pinned original consensus/src/model/stores/headers.rs,
database/src/registry.rs, database/src/access.rs, database/src/key.rs
and Cargo.lock in RUST-SHA256.txt. Original registry defines compact
header prefix 9; original CompactHeaderData consists of daa_score u64,
timestamp u64, bits u32, blue_score u64 in that order. Original cache-miss
get_compact_header_data reads that typed value. Actual unchanged
impl From<&Header> for CompactHeaderData body and exact field
declaration compile in independent local Rust1.85.1 adapter with the
four required original scalar fields; no real serde/bincode crate
execution, original complete Header or RocksDB backend is claimed.
Independent manual fixed-int LE encoding of these four scalars matches
Python struct.pack and Blood's native output byte-for-byte. This is
source-derived 28-byte record framing and exact physical key parity,
not a raw original DB dump or authoritative full serialization migration.
Original full/compressed header storage, legacy compressed-parent
migration, full+compact insert/delete atomicity, full-header cache
fallback and concurrency remain separate work.

Uses prior sealed public original Custom450 Devnet skip-PoW archive,
exact 1,200 canonical header preimages, binary SHA256
6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25.
That is the existing archive-post-elected-header-context/FIXTURES.json
header pin; six original sibling block IDs and timestamps additionally
match its actual-row receipt. reference.py independently parses and
recomputes **all 1,200** keyed BLAKE2b header hashes and selects the
13 fixed original rows 0, 211, 320, 602, 603, 604, 605, 606, 607, 656,
657, 658, 659. No large archives copied; reference materializes only
13 bounded preimages as private test input, including distinct original
difficulty/timing/score and sibling records. Archive history is the
previously verified source, not proof-of-work or current admission.
No raw source data, compiler binaries or generated DBs in artifact.

## Actual implementation

Uses the frozen previous ordinary DbKey constructor in the existing
versioned-store-keys package; exact physical key 09+raw hash32, not
a generic prefix scan or version suffix. The existing header-parser
native canonical preimage parser and native keyed hash independently
recompute supplied ID, then actual typed fields produce the 28-byte
compact value. Exact source digest and value digest independently
allowlisted from reference receipt for only those 13 archive rows.
No fixed output bytes are looked up by the runtime. Mismatched ID/value,
altered source, unknown ID or unpinned preimage refuses. The new index
is a private **compact-only** sidecar derived from actual previous
archival source; original consensus full header/active state untouched.

Stages exact prior retained singleton journal source and existing
physical snapshot/read/replay/append logic; removes all unrelated
synthetic value and mutation routes. New KBHCDAT1 local snapshot
magic and narrowed only-09/hash32/28-byte-value schema cannot be opened
as the previous synthetic or actual node store. Empty revision-zero
checkpoint retained; one actual new compact header per durable frame
and revision. Cold reads verify entire complete WAL, including every
historical state and monotonic exact prior rows with no deletion or
replacement, each key and compact value exact roster digest. Every
header count equals revision and at most 13, no fake arbitrary DB
state. Independently expected active and historical generations bound
by existing nofollow read guards; cold query exposes exact compact
bytes and all four scalars, or null when a historical generation has
not yet imported the ID. No spendability, current closure or authority.
Every write requires canonical private compact-header-index-lab-*
path with regular nofollow/single-link CP/WAL, exact generation+plan+
destination pins and explicit --archive-compact-only. These pins are
consistency checks, not identity/access-control secrets; private
single-writer lab only, no production concurrency/power-loss claim.

    compact-index init /private/compact-header-index-lab-test EMPTY_PIN --archive-compact-only
    compact-index plan /private/compact-header-index-lab-test ACTIVE_PIN BLOCK_ID SOURCE_PREIMAGE
    compact-index apply /private/compact-header-index-lab-test ACTIVE_PIN AFTER_PIN PLAN_PIN BLOCK_ID SOURCE_PREIMAGE --archive-compact-only
    compact-index lookup /private/compact-header-index-lab-test ACTIVE_PIN REVISION HISTORICAL_PIN BLOCK_ID
    compact-index recover-info /private/compact-header-index-lab-test
    compact-index reconcile /private/compact-header-index-lab-test COMPLETE_GENERATION INCOMPLETE_WAL_SHA --archive-compact-only

The last two use the previous existing bounded recovery owner inside
the same native package. All completed history stays unchanged; if a
real interrupted append leaves an incomplete suffix, exact raw WAL is
durably quarantined first and only complete prefix restored before
retry. No arbitrary delete, import permit or live network route.

## Measured verification

- 2/2 VM and 2/2 native release tests, check OK, zero lint. Real original
  CompactHeaderData conversion via compiled adapter, exact independent
  original scalar field bytes across 13 authentic rows.
- 162 actual native invocations, 112 success and 50 expected refusal
  exits, 67 cold lookups, 14 retained generations. Independent exact
  physical CP/WAL image/CRC/key/value/generation/plan oracle. Duplicate,
  stale, wrong ID/preimage, wrong plan/destination/path, corrupt typed
  values with valid physical CRC, unknown physical header key with
  valid CRC, and later invalid change refused without disk mutation.
- Actual stable-sync SIGKILL on all four cuts of authentic final row
  insertion after 12 complete committed rows. Three incomplete recover
  with exact quarantines/retry; final complete commit cold opens and
  refuses duplicate retry. All 14 generations preserved, byte-identical
  latest complete file across all crashes: SHA256
  1c489ca40569f03208870d5f3ef85cddefe0504224191160b4b63b758b96ff50.
  Real process termination, not hardware power-loss.
- One external typed read API positive, two sealed-plan probes denied;
  31 exact staged Blood files per normal/probe, probe-only stable-write
  stop hook, no network beyond loopback in private namespace.

## Reproduce

    BLOOD=/verified/blood RUSTC=/local/rustc ./verify.sh BLOOD_PORT PRIOR_SINGLETON_HISTORY RUST_REFERENCE PINNED_ARCHIVE_HEADERS_BIN NEW_SCRATCH

Use verified Blood 0.0.22, LLVM/Clang19, local Rust1.85.1, Python3,
Linux user/network/PID namespaces. Prior frozen singleton-history
package manifest SHA256
070b472d3207d4e864948cc9e15f3cd285e33176e4e683a7293ebbd6dd68bed6.
The previous stage checks exact pinned base Blood source. Additional
header/parser/key package/source and original Rust checksums provided.
Source archive binary can come from prior exact archive-live-smt-
depth-virtual / archive-post-elected-header-context materialization;
use unchanged pinned 1,200-record file, not a network capture. Fresh
run regenerates compiled original conversion receipt and exact physical
verification receipt, compares both byte-for-byte. No new external
network, live state, keys, signing, funds or mining.

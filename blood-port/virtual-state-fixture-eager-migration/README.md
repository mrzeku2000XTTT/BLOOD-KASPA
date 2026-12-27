# Exact-fixture typed VirtualState eager migration through existing retained singleton journal

This narrowly scoped Blood integration exercises the actual typed versioned
singleton eager-read path and physical durable journal on exact
source-derived historical record fixtures. It builds on the previous
bounded VirtualState field decoder, uses real typed UTXO diff conversion,
then performs the existing singleton planner's legacy put-current/delete-
legacy writes in one existing atomic frame. **Only exact pinned fixture
pairs are executable**. This is neither an authoritative production
VirtualState migration nor current/live state admission.

## Explicit proof boundary
- Rusty Kaspa v2.3.0 exact 2607c4629fe3eddad4e957247c6955358fc96e04;
  original source digests pinned in the earlier frozen virtual-record package.
  That package actually compiles the extracted original SeqCommit
  serialize/deserialize/from_legacy_digests and original
  From<PreToccataVirtualState> implementation against documented
  std-only independent adapter. The independent Rust and Python field
  framing receipts match byte-for-byte. The local original serde/bincode
  library dependencies remain unavailable, so **this is not authoritative
  real original library serialization parity**.
- Three source-derived complete legacy records (original test outer
  state shape plus prior pinned typed UTXO diff vectors; additional
  nondefault field/empty and multi-digest controls), two direct current
  records, and exactly the projected current rows are pinned from that
  frozen independent receipt. These are test/historical-format record
  fixtures, not captured original RocksDB raw production database rows
  or actual Kaspa chain states.
- Exact permitted source SHA256 and projection SHA256 pairs are generated
  into the Blood package at staging from the previous checked receipt.
  The runtime computes all output bytes with the actual typed codec; the
  allowlist does **not** supply raw output values. A well-formed row with
  altered parent hash decodes successfully in the read-only inspection
  route but is refused by the executable eager fixture gate.
- Existing owner KBSGLDB1 private synthetic journal, no original RocksDB
  writes, production database, active state authority, public peer, miner,
  wallet, signing or funds. Scope requires a canonical local
  singleton-history-lab-virtual-fixture-* directory, the existing nofollow
  regular/single-link path guards, exact active generation, plan and
  destination pins, and an explicit fixture-only apply flag. Generation
  pins are consistency checks, not access-control secrets. Single-writer
  isolated lab only; no concurrent arbitrary-writer or power-cut claim.

## Actual storage integration
Extracts the earlier typed-owner snapshot-claim construction into one
private helper shared by historical read-only inspection and eager fixture
application, without any new record parser or journal. Calls actual
versioned singleton read_plan and validates its exact ordered reads and
write/cache steps. On legacy selection, expected current-put then
legacy-delete then conceptual cache publication. These physical effects
are lowered to the existing compare-exact-old row remove and new row add,
stage/replay and real durable append_commit. A live read uses only the
existing current row and does not append; even a live empty-digest record,
whose canonical projection differs from the raw current byte string,
stays unchanged. A selected corrupt live row never falls back to legacy.
No unknown operations or writes to other keys. Exact whole snapshot and
complete retained journal history are checked before and after native
append; the revision-zero checkpoint never rotates. Historical revision
reads remain available and the exact original raw legacy row is retained
in the earlier generation.

Native executable:

    eager fixture-plan /private/singleton-history-lab-virtual-fixture-record ACTIVE_PIN
    eager fixture-apply /private/singleton-history-lab-virtual-fixture-record ACTIVE_PIN AFTER_PIN PLAN_PIN --source-derived-fixture-only
    eager typed-owner-review /private/singleton-history-lab-virtual-fixture-record ACTIVE_PIN REVISION HISTORICAL_PIN

Existing typed-owner-review and inspect remain read-only. Missing,
malformed, well-formed unpinned, stale generation, wrong plan/destination,
wrong root, symlink/hardlink and corrupt journal refusals do not change
disk. Prior synthetic owner seed/recover-info/reconcile binary is called
only to initialize private exact fixtures and preserve/quarantine the
existing classified incomplete WAL, never to make a typed current write.

## Measured verification
- Actual native check and zero lint; 11/11 VM and 11/11 native release
  tests including earlier typed field vectors, legacy source-derived
  fixture plan exact output and retained replay, scope rejection, and
  existing singleton policy tests.
- 276 native process calls (192 success, 84 expected refusal exits);
  47 of these prior isolated synthetic seed/recovery commands. 3 exact
  legacy migrations, 2 current-format no-write cases, dual live precedence
  without mutating legacy, valid-but-unpinned refusal, strict scope/path
  and argument refusals. 61 cold historical reads.
- Independent Python byte-level oracle verifies checkpoint, complete
  WAL header, exact ordered physical remove/add, resulting image,
  generation/plan hashes, and unrelated rows. Actual real SIGKILL at
  all 16 stable-write cuts of the smallest legacy fixture. At 15
  incomplete cuts, unacknowledged state is refused; existing recovery
  writes exact quarantine and restores only complete prefix, then typed
  migration retries successfully. At final complete cut, cold reopen
  accepts the new generation and refuses replay of the old plan. All
  cases re-read both historical raw and migrated current values, preserve
  initial checkpoint and complete prior history. Every recovered final
  WAL for this fixture: SHA256
  1c1fc36cb5539786203cbba025b65f0b9f817bbd24b1443b69a0df9fbdd9d727.
  Not hardware power-loss testing.
- One external plan API positive, two private/sealed plan access refusals;
  34 exact staged Blood files per normal/probe source tree. The only
  probe-specific source change is the prior test barrier after actual
  stable sync. Fresh reproducible inputs are SHA-pinned with receipt
  comparisons.

## Reproduction
Parent package manifest SHA256:
- prior singleton history: 070b472d3207d4e864948cc9e15f3cd285e33176e4e683a7293ebbd6dd68bed6
- prior typed virtual record: 100365d8774663c8d83de471d36e3aabc71099f8359277bee89f3fa65dbf7cb5

These exact source-only dependencies are required. The previous virtual
record stage verifies prior singleton package and exact upstream source
ledger (original Blood project base af165877c1a14147f301f0ef1d7136371c74806b).
The Rust reference receipt is regenerated offline with the original
source pins and compared before executing the current fixture harness.

    BLOOD=/verified/blood RUSTC=/local/rustc ./verify.sh BLOOD_PORT PRIOR_SINGLETON_HISTORY PRIOR_VIRTUAL_RECORD RUST_REFERENCE NEW_SCRATCH [PREVIOUS_SYNTHETIC_SEED_BINARY]

Linux, Blood0.0.22, LLVM/Clang19, Rust1.85.1, Python3, isolated user/
network/PID namespaces. Existing seed binary optional (else rebuilt).
Source-only artifact; no generated compiler database, executables,
raw test stores or captures in publication.

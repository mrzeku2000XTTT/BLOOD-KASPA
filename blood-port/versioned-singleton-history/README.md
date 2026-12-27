# Durable native versioned singleton with retained generation history

An additive bounded Blood owner integration of original CachedDbItem
and the previous verified versioned-singleton-item policy. **Synthetic
test codec only**, exact physical VirtualState key layouts (28 and
28,1), no actual VirtualState bincode, virtual consensus, LKG
publication, live node, signing, mining, public peer or current state.
Not a separate consensus engine or production storage format.

## Exact reference

Pinned Rusty Kaspa v2.3.0
2607c4629fe3eddad4e957247c6955358fc96e04, original database/src/item.rs,
key.rs, registry.rs, writer.rs and consensus/src/model/stores/virtual_state.rs.
The previous original CachedDbItem method extractor and independent
fixture generator are reused unchanged; with restored Rust1.85.1
compiled exact original method bodies reproduced all **180** reference
traces, 56 deliberately injected adapter I/O failure cases. Std-only
in-memory adapters and explicit synthetic legacy/current codec, not
real RocksDB/bincode or production lock behavior. See REFERENCE-RECEIPT.

The native owner uses the exact same prior diagnostic fixture codec:
legacy bytes aa + u8, current bb + u8, legacy conversion adds 10
with u8 wrapping. Original eager legacy read publishes live then
deletes legacy, then cache; original cold update through legacy instead
writes current only, retaining legacy; live presence always wins,
even corrupt live (decode failure is never a legacy fallback).
Original cold method report is produced by the **actual existing
singleton policy** using decoder results bound to exact physical row
bytes. This is an owning synthetic test codec rather than a caller
assertion that arbitrary state bytes are valid.

## Durable native integration

One scoped checkpoint magic KBSGLDB1 (not KBDIFDB1, KBP10DB or RocksDB);
previous bounded snapshot codec adds only permitted unversioned
singleton [28] alongside existing [28,1]. Other accepted rows remain
byte-identical. Exact previous journal frame, CRC, physical nibble
encoding and stable sector append/recovery implementation reused.
No new WAL parser: one staged narrow refactor of existing replay
into a shared function that optionally retains the requested
historical image **while still validating every subsequent frame
through the complete latest WAL**. Normal replay uses the exact same
core with no history capture. Snapshot checkpoint must be revision
zero and journal anchor must match it. No normal operation rotates or
overwrites the revision-zero checkpoint or prunes old committed frames.

- prepare on exact cold snapshot invokes actual prior read/write/update/
  remove plan and consumes only its exact physical put/delete intents
  for the two permitted singleton keys. Original logical cache-set
  intents are bound into the plan digest but not presented as committed
  durable data; this cold owner does not publish an LKG or cache.
  Private ordered effects coalesce into one exact old/new row batch,
  stage via actual existing persist.stage. Atomic local coalescing is
  deliberate improvement over unsafe partially visible multiple
  original I/O actions, not a claim of exact original disk failure semantics.
- plan_disk and apply require exact generation SHA256 of
  KBSGLGEN || canonical revisioned snapshot. Apply requires expected
  before, after and exact plan digest (binds action, arg, both full
  generation pins and exact ordered original intent hash).
  Reopens all history again before commit and checks successor afterward.
  Eager successful legacy read atomically writes current and removes
  legacy; live read is physically read-only; write/update/remove
  follow original plan. Actual complete frame sequence increments
  generation only if physical actions were required; no-op clear
  actions still advance when original methods emit physical operations.
- historical(dir,expected_active,requested_revision,expected_historical)
  verifies **complete** retained journal from original base to active
  state, requires exact active generation and separately exact requested
  historical generation. Never mints missing history from a caller
  snapshot. No write or eager migration when inspecting older legacy
  state. Re-checks complete disk WAL, current and requested historical
  pins before returning. Corrupt complete later frame blocks an earlier
  historical read. Later valid current generation does not substitute
  for stale expected active. Missing revision is explicit MissingGeneration.
- At the previous 64-frame bound, mutating plans and operations refuse;
  never checkpoint/rotate to free capacity. Physically read-only current
  read remains available. All 65 generations (including revision zero)
  remain in the exact retained journal.

## Recovery preserving every acknowledged byte

Incomplete WAL refuses history/read/write operations rather than
claiming its verified prefix is the intended last acknowledgement.
recover-info exposes only classified prefix generation, full WAL SHA,
verified/total length and incomplete flag to reconcile an uncertain
commit. Explicit reconcile requires that exact independently reconciled
prefix generation and exact uncertain raw WAL digest. It stably writes
all uncertain raw WAL bytes to immutable quarantine-<sha>.wal, checks
existing same-named content exactly (never overwrite a conflicting
quarantine), re-opens/verifies same complete prefix and uncertain bytes,
then durably replaces only WAL by **exact previously complete frame
prefix bytes**. Revision-zero cp and every prior acknowledged frame
preserved; raw uncertain evidence remains immutable in quarantine. A
crash between quarantine and prefix replacement is idempotently resumed.
A complete but unacknowledged frame is not discarded; it cold-reopens
as successor. Fully formed corrupt frames aren't repairable through
this action. On I/O ambiguity reopen rather than blind retry.

Private absolute canonical directory basename singleton-history-lab-*
(required existing), no symlink/alias root, regular separate nofollow
single-link checkpoint/WAL, dev/inode identity guards before/after
reads. Trusted private single writer and stable ancestors still
required; not multiprocess locking, hostile filesystem race defense,
hardware power-failure or cryptographic authenticated chain authority.

## Native entry

    singleton-lab seed DIR SNAPSHOT BASE_PIN --synthetic-owner
    singleton-lab plan DIR BASE_PIN read 0
    singleton-lab apply DIR BASE_PIN SUCCESSOR_PIN PLAN_PIN read 0 --synthetic-owner
    singleton-lab plan DIR ACTIVE_PIN write 77
    singleton-lab history DIR ACTIVE_PIN HISTORICAL_REV HISTORICAL_PIN
    singleton-lab recover-info DIR
    singleton-lab reconcile DIR VERIFIED_PREFIX_PIN UNCERTAIN_WAL_SHA --preserve-incomplete-history

Other original cold actions update u8 delta and remove 0. Plans,
successful applies and historical readbacks are machine JSON; origin,
result/read keys, exact physical operation counts, generations and
pins. No raw current-state authority. Codes 0 success, 2 argument/
resource bounds, 4 path/corrupt, 5 stale/binding, 6 incomplete, 7
uncertain disk commit, 8 missing generation, 9 missing singleton,
10 codec failure. All synthetic lab writes require explicit apply
or seed action and exact pins.

## Verification and reproducibility

216 actual native CLI calls (186 successful, 30 expected refusals).
27 native cold historical queries. Sequence legacy eager read →
physical read-only live → write → wrapping update → remove, all
five actual generations retained, independently exact checkpoint/WAL
CRC and SHA bytes. Also cold legacy update leaves legacy + live and
live wins, malformed present live refuses fallback, stale/missing
historical pins, missing/symlink/hardlink files, rotated checkpoint
and corrupted later complete frame fail closed. Separate native
64-frame sequence captures 65 actual retained generations and exact
independent complete WAL; 65th write and future generation refuse
without any mutation. Valid current read at bound does not add frame.
Four **actual SIGKILLs**: all three physical stable-write boundaries
of append after an already acknowledged original frame, plus after
exact incomplete-WAL quarantine before replacing prefix. Fresh normal
native processes recover and verify all original history, including
quarantine conflict refusal and exact old prefix preservation.

Original Rust 180 trace comparison passed. New 2/2 VM + native-release
tests plus 14 selected local prior policy tests per engine (one
nonlocal omitted by query-v2 scope), check/lint zero, one positive
external typed API and two private-field denials.
20 exact normal/probe staged Blood sources pinned. Tiny synthetic
fixture only; no large archive replay, raw captures, executables or
database bytes included.

    BLOOD=/verified/blood RUSTC=/local/rustc ./verify.sh BLOOD_PORT RUST_REFERENCE NEW_SCRATCH

Use local verified Blood0.0.22, LLVM/Clang19, Rust1.85.1, Python3 and
Linux user/network/PID namespaces. Both compiler library paths must
be available; no downloaded source or public peer. Separate new scratch
directories only. Exact prior source pins and deterministic receipt
regeneration. No GitHub mutations.

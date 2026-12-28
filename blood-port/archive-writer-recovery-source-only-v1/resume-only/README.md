# Explicit cold staged archive append recovery (source64)

**Source-only, all new tests UNRUN.** Existing actual isolated archival
proof/trusted/UTXO owner, not a new database or current consensus owner.
Prior native package verified 36 fresh processes and two real SIGKILLs
after immutable objects+manifest became durable but before active pointer
publication. Those tests resumed by calling append with the externally
supplied raw received stage again. An already fully staged unpublished
next APPEND has enough authentic on-disk bytes to restore its typed plan,
without obtaining the stage again.

This proposal adds one operation to the same private-prefix serialized
single-writer bundle-durable owner:

    resume_staged_append(prefix, before_id, pending_id, anchor)

The caller must have recorded the exact pair from the previously verified
active View and prepared Plan. The pair is an explicit selection, not an
authority. Existing independently pinned original source/plan Anchor and
actual active owner are mandatory. It checks both IDs before access,
reopens the real active generation; stale base refuses before pending
object access. Pending manifest must be the exact next revision and +1
phase transition, same source binding and preceding refs. Only the next
stage object it references is read from disk using existing exact
filename/digest/shape checks. Existing sealed prepare_append fully
revalidates the stage, then existing load replays all predecessor/stage
bytes, including prior rollback history constraints. The derived encoded
Plan and staged bytes must match exactly. Pending is not an active View.

Freshly reopen and compare the base again, then use the existing small
stable 72-byte active pointer publication, with no stage_plan, new object,
immutable rewrite, initialization, repair, rollback, or unknown orphan
discovery. Full immediate readback must equal the expected Plan. After a
write attempt, failed verification is CommitUnknown, not a statement of
no write. If already published and exact active append plus immediate
predecessor are verified, return the same active view without writing.
Already-published rollback is refused. A later active revision is Stale;
the caller cannot replay an earlier pending object over it.

The existing typed View/Plan/Anchor and all wire/manifest schemas,
existing prepare/commit/stage_pending/rollback/history/status code and
all old package manifests remain untouched. A genuinely published phase3
may expose the old actual archival-only complete Review; no current
authority, original physical DB status, active current UTXO write,
peer request or task is obtained. This is expressly not physical locking,
arbitrary concurrent writer tolerance, hostile rollback/ABA or power-loss
atomicity (prior actual kills occurred only at prepublication barrier).

## Separate local offline CLI source profile

Old verified CLI remains unchanged on main; this versioned overlay adds
two modes but retains exactly old argument count and required
--archive-skip-pow-only. No network capability, daemon or RPC route.

- plan-append: with exact original source/plan pins and separately
  supplied authorized raw stage, return only typed verified plan's
  before/pending IDs and archive-only flags, read-only. Save the pair
  before staging.
- resume-staged-append: same source/plan binding, single lowercase
  64hex:64hex pair instead of raw stage filename. No new raw file load.
  Use existing stage command for stable unpublished stage/manifest.
  Resume only an already verified explicit APPEND on its old owner.

Standalone source stage prior240 ->241: one new library source, one
modified local CLI. Prior stage raw ledger exact; predecessor has older
component-wise sort order, proposed map canonical POSIX lexical order.
Peer119 stage prior385 ->386: one new library source, no CLI or existing
file change. This is a separate additive source profile only; it does
not wire the later cold peer source67, captured transport, or normal IBD.

The supplied compose_source.py independently verifies exact packet and
explicit exact predecessor stage file inventory, all bytes, and proposed
overlay in memory only. No stage output, compilation or execution.

## Runtime and prior evidence

Old package remains frozen with actual 36-process/2-SIGKILL receipt.
These prior successes do not prove the new path. Proposed harness requires
the exact separately authorized original actual capture and independent
fixture/trusted receipt, exact source/plan and fresh binary, inside a
separately reviewed bounded local isolation. It saves old/next plan pins
before staging, kills only own fixture child after full staged barrier,
removes only its disposable supplied raw stage copy and resumes from
manifest+stage store, verifies immutable file bytes and identity stamps
and exact pointer-only changes. Missing/divergent/forged/stale/rollback
controls and idempotent no-write checks remain UNRUN. No actual raw
capture or private state is included or exercised here. No public peer,
current state, compiler/VM/native run, live writer or production change.

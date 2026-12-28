# Optional guarded archive proof bundle writer profile (source65)

**Source-only. All proposed compiler, VM, native, lock and recovery tests
UNRUN.** This versioned profile depends on exact independently reviewed
source64 manifest 4c4dc916bbab4ce1fc05aa3453b22587a782febd600492bd2ccb2b374bfa4545.
It preserves the old canonical archival pruning bundle implementation and
its prior 36-case / 2 prepublication SIGKILL receipt. No old evidence is
attributed to this new source. The new source64 staged-append recovery
remains selectable as separately scoped serialized-writer source. This
guarded profile closes the cooperating cross-process writer gap; do not
run older unguarded binaries against the same private directory.

Existing Fs-only Blood 0.0.22 SystemFs pin has native open, fstat, FileId,
native descriptor witness and advisory ExclusiveNonBlocking lock, which
delegates to the native std.os.flock. See exact upstream source and
released signature pins. The guarded owner uses a read-only nofollow
native descriptor for the **existing canonical private parent directory**,
not the replaceable active pointer inode. No new lock file or sidecar;
no create/truncate/open-for-write for lock. Require absolute canonical
Unix prefix (no empty/dot/dotdot/repeated slash/backslash/NUL/root parent),
actual resolved parent exact path, directory mode not group/other
writable, present native descriptor, actual lstat/fstat matching FileId
before/after lock and before/after checked writes. If nonblocking lock
returns WouldBlock, use existing Error.Stale; any unavailable native
lock/open/scope fails closed, no unlocked fallback. No new enum or caps.

All existing public mutation entry points in the guarded source profile:
initialize, commit, stage_pending and source64 resume_staged_append
acquire the same private directory lock, retain FD through every stage
and active pointer durable write/readback, and close on all structured
exits. This is conservative exclusion across *all* guarded archive
prefixes in one directory, not only identical prefixes. SIGKILL must
release the actual native descriptor via the OS; that target is UNRUN.
A held stage_pending lock is released before returning the immutable old
View, not a lock carried into a later commit. Later commit must acquire
anew. Source64 exact idempotent resume also acquires the guard but writes
no files. Existing read-only audit/reopen/history/plan-append remain
read-only and do not hold a writer lock.

The old private stable helper is now restricted to exact existing owner
tags active/manifest-/stage-, not arbitrary caller paths. Each target and
the checked parent are revalidated on the existing actual path; present
regular single-link same-device file only, resolved path exact, repeated
file identity/shape/time sample before write. Alias/missing-required
records refuse. Existing already typed/replayed old and candidate View's
bounded actual immutable manifest ancestry/stage path roster is checked,
including rollback-retained stages; existing frozen/load/bind and
original wire replay remain the source of evidence, not this path guard.
No extra storage schema or alternate writer. Existing normal stage
immutable stable byte behavior is retained; source64 resume still performs
only the small active pointer write, not re-staging old objects.

The guarded activation rechecks exact intended old active predecessor
(None only for initial plan) after staged immutable replay and before
existing durable pointer publication. Stable write attempt failure or
any subsequent failed readback/owner validation returns CommitUnknown,
not a refusal promising no write. Failure before pointer publication
may leave already-written valid orphan objects as in old owner. No
auto-adoption, repair, arbitrary missing object reconstruction or
current admission. Exact archived predecessor and no-replacement history
checks unchanged.

**Scope, not a universal interprocess lock.** Only cooperating writers
of this guarded profile with the real Linux/native advisory flock
semantics, within an authorized stable private directory. Older binaries
or direct mutators don't honor it and cannot coexist. No claim against
malicious directory/ancestor rename, mount alias, noncooperating writer,
hostile ABA, arbitrary custom Fs provider, NFS unsupported flock, power
loss, multi-store transaction or original DB physical authority. This
requires the real native Fs witness and refuses unsupported lock rather
than pretending that a sampled pointer digest establishes exclusion.

## Exact source overlay

Source64 standalone241 ->242, peer119 library386 ->387. Only existing
disk.blood and resume_append.blood modified in this profile, one new
private guard source. Exact old read-only disk helper bodies, original
wire/manifest codecs and source64 private plan/replay behavior preserved;
standalone CLI unchanged from source64. Source-only verification uses
explicit predecessor stage and exact manifest; default in-memory only.
Local derivation validates exact predecessor and source interfaces, no
prior code edited, no new package or workspace capability.

## Future bounded acceptance

Proposed verify_guarded.py.proposal: exact authorized old actual archive
capture/fixture/trusted proof/source/plan predicates and new exact native
binary in fresh private isolated root. Actual separate Python process
holds native directory flock while distinct native target calls seed,
append, stage, rollback and resume; Stale/no changes required. Normal
operations after close or actual holder kill validate all prior exact
bytes. A fully persisted phase2 pending append resumes after holder kill
without external raw stage file, only active pointer changes; exact retry
no writes. Alias/weak-parent/hardlink controls refuse. Actual target
native lock interoperability and process death release remain unrun. One
own test holder SIGKILL is NOT an archive-writer crash or power-loss
proof. Repeat prior36 + source64 new29 (two own archive stage SIGKILL
targets) and existing codec/privacy tests under new separately qualified
serial capped native lane; no new runtime result inferred. Actual fault
injection for commit-unknown after pointer attempt still future.

No compiler/build/socket/actual lock acquisition/DB or pointer write
occurred in this source proposal. No original or current authority,
public traffic, private raw capture, separate store or remote route.

# Bounded staged candidate-object reclamation (private archive lab only)

This additive native Blood 0.0.22 module reclaims unreachable staged files of
the prior recorded dynamic candidate journal. It is not a state pruning
engine, production database compactor, current candidate writer or live
transport. It never removes a committed generation or any data object
reachable by the complete active manifest ancestry.

## Exact, conservative work list

1. The caller must explicitly use an absolute canonical **private lab**
   directory whose own basename begins `candidate-gc-lab-`, with candidate
   prefix named `record`. The independent expected active generation pin,
   exact original Local211 source, and exact bounded next observation delta
   are mandatory. A local regular single-link `GC-LAB-AUTHORIZATION` file
   must be exactly `KBDGCL01 + localSource32 + activeGeneration32 +
   stagedGeneration32 + SHA256(first104 bytes)`. This is an explicit lab
   opt-in marker (not proof of user identity or a security sandbox).
2. Fully reopen every committed manifest, event and content object through
   the same opaque archived `CandidatePrefix`, then derive the exact next
   staged plan from the actual current observation protocol state. The
   caller provides no arbitrary object path, name or deletion hash.
3. Compute the complete reachable committed object and manifest name set.
   Repeated raw envelope objects can be shared; any object present in any
   committed generation is **protected**. Inventory the fixed
   `record-candidate-*` namespace. Unknown orphan object or manifest names,
   non-regular files, corrupt staged content, links, missing/corrupt committed
   history, stale pin or wrong plan/marker refuse before deleting anything.
   Other lab files are never deletion candidates, including the original
   separate-process resume anchor.
4. Eligible targets are precisely existing content bytes of the one
   validated staged successor and its immutable manifest (if present),
   excluding committed reachability. No recursive deletion, no directory
   wildcard removal, no unverified orphan payload, no automatic selection
   among divergent staged manifests. Missing staged objects are allowed:
   an earlier stage or reclaim may be interrupted.
5. A dry plan reports exact active/source/staged pins, deterministic plan pin,
   protected shared count, committed counts and exact eligible names/bytes.
   Reclaim re-derives this plan, rechecks canonical directory identity, marker,
   current active pointer, nofollow regular single-link exact byte contents
   before each deletion; removes the **unreachable staged manifest first**,
   then its orphan data, syncing the parent directory via Blood
   `std.sys.Fs.sync_dir_os` after each pathname removal. It cold-reopens
   all committed history and re-inventories the successor at completion.
   Empty exact retry is idempotent. Stale post-publication reclaim refuses.

Bounds from the original candidate journal: ≤512 recorded events/4 MiB raw
envelopes, ≤64 generations, ≤32 observations per staged delta. This GC
processes a private directory inventory of ≤1,024 entries and ≤33 target
files per call. The existing Blood `Fs.list` materializes the directory
before applying the entry cap, so this is not an adversarial unbounded
directory traversal guarantee.

## Private lab only

```sh
gc plan /private/scratch/candidate-gc-lab-name local-prefix.bin EXPECTED_ACTIVE delta.bin --archive-candidate-gc-private-lab-only
gc reclaim /private/scratch/candidate-gc-lab-name local-prefix.bin EXPECTED_ACTIVE delta.bin --archive-candidate-gc-private-lab-only
```

The authorization marker pins the exact next-stage manifest digest; see
private harness for canonical construction. `reclaim-one-stop` is a
supervised process crash-test action that removes/syncs exactly one eligible
file, emits its stable barrier receipt, then blocks. There is no candidate
publication command in the GC executable. The actual earlier candidate
writer can later re-stage/replay the same observations and publish the same
exact generation.

The GC requires a **dedicated serialized single-writer lab copy**, no
concurrent receiver/committer, no link/rename races, and a separately
expected pin from a trusted source of local provenance. Current active
pointer checks do not constitute a multi-process lock; the older writer does
not acquire a GC lock. This test proves actual process death **between
completed stable filesystem operations**, not power-loss/mid-syscall,
distributed/concurrent transactional safety, fsync behavior on every
filesystem or production readiness. No operation here accepts live
`Acquired`, current state, wallet funds, public network or current
consensus authority.

## Evidence

Actual private tests copy (never modify) the prior actual original 157-file
candidate store and the actual separate-process native 38-file restart
candidate+anchor store. Exact independently verified prior historical
prefixes and existing immutable native object bytes are used to form a
private lab copy. The earlier native candidate writer then stages exact
recorded original observation deltas and is actually SIGKILLed at the
supervised stable boundary. The GC is actually SIGKILLed after two stable
removals, resumes from real persisted partial deletion, and preserves every
committed byte. The actual 38-file restart copy includes its nonce594
source/route/report anchor and is physically unchanged after staging and
reclaiming a private recorded-successor plan; this is not a new live
reconnection or continuation of another process's socket.

`PROVENANCE-VERIFICATION.json` includes exact removed pathnames and byte
counts, native output receipt crosschecks and independently validates the
actual separate requester PIDs, original 37 recorded observations/11
recorded bodies + 97 actual newly received bodies in the previous Network
run. No original actual candidate/restart source store or current store is
written.

For reproduction: verified Blood 0.0.22, Clang19 native environment,
previous verified native candidate journal binary, exact prior original
local source and actual private recorded stores:

```sh
BLOOD=/verified/blood ./test.sh FRESH_SCRATCH VERIFIED_PRIOR_WRITER LOCAL_PREFIX_BIN ACTUAL_FULL_PREFIX ACTUAL_RESTART_PREFIX
```

The harness creates and exclusively mutates its own lab copies; there is
no remote transfer or user real state operation.

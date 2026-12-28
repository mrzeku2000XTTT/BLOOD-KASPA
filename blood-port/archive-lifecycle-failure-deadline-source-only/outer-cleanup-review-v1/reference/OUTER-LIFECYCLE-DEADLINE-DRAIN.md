# BK005 / PR150 additive outer caller correction — static contract

Architect review #150 comment 8141464893. Main
641fa30e5e6724e716503c0cb024d86acb820d20; prior exact PR150 head
17688705ff67c0b51ae77c16fc2b51c3d22251c7; frozen #143 dependency
15b0559d9adaf61dab7cd998f84fc6442b7655fa. Source-only review and
unexecuted expected behavior; no activation, import, compile, socket,
actual elapsed observation, frozen-source edits or previous equality
waiver. This is an independent lifecycle/deadline review, not the
outer caller implementation.

## Exact prior source observations

Fetched the original main
`blood-port/archive-live-on-demand-peer/verify_live.py` at exact current
main and verified Git blob
553ae093e412231ce71a292681ebf63b1f79e2d1, SHA256
4cb121ef160b0d049230d1623ae4f6a0d7823ea996abfdc542d09e24fd243489;
byte-identical to frozen source. Read only, never imported/run.

- Original lines26/28: producer and provider Popen results are assigned
  to local handles before readiness assertions, but they use inline
  output file opening and legacy split cleanup. Explicitly reserve the
  two owned records before launch and assign returned Popen directly
  into each record before other operations, inside scoped output file
  handling. Retain all original identity/readiness assertions. Null
  record means no returned handle, not a process to stop.
- Original line43: ordered upstream frames exactly equal original prior
  corpus, sender/receiver raw equality, exactly459 frames.
- Original lines45/68: proof/state hash baselines established, and exact
  state comparison/check before declaring success.
- Original lines71–72: accepted capture is written before receipt; receipt
  SHA is then read from capture file. Both are written while still inside
  the case body, before finally. The line73 short-circuit sequence
  `stop(c);stop(s);check()` can skip stop(s) and check if stop(c) throws;
  a cleanup failure can leave falsely-looking accepted output.
- For the additive BK005 outer overlay, the original legacy requester
  loop is replaced by exactly one separately pinned inner BK005 fixture
  hook. Do not run both or reinterpret the old matrix as the new one.
  The corrected inner driver's own exact source at prior head has Git
  blob 74bd747d5029103f75aa1b71a43bbbb950a44023, SHA256
  c9774ca9eba4816922319f4ac6762a79bda60069c5e06f64fb07be23d9f06a34;
  verified exact local match. Its frozen parent ownership policy remains
  inner requesters/fillers only.

## Ownership and independent draining

The outer adapter owns exactly two real process launches: original
upstream producer (`s`) and isolated archive provider (`c`). Each
successful Popen becomes an owned process object immediately; no PID
assertion, READY check, stream-context exit or other fallible operation
may strand it before registration. If Popen itself raises without
returning a handle, no invented process. Output files must be separately
scoped, and the returned handle retained even if file context exit
raises. Only exact owned process objects and their original explicitly
owned child groups may be stopped/reaped; no PID/name scan, unrelated
process, public network or broad signal.

The inner verified fixture owns requester/filler handles, plus scoped
probe socket. It drains its own children via the independently reviewed
cleanup v2 source. They must not also appear in the outer registry.
Outer must still drain producer/provider if the inner body or inner
cleanup raises; that inner exception remains a primary failure, not
an excuse to skip outer cleanup. Conversely, inner must not stop outer
producer/provider. Expected normal reversed owner order is provider then
producer, preserving previous intent. Each attempted stop and post-stop
terminal check are independently guarded; failure for provider never
prevents producer's attempt.

After every outer owned handle attempt, independently attempt final
isolation verification and both proof and state exact-disk rechecks.
Do not use a short-circuit conjunction that skips the latter when first
fails. If a stop or poll reports live/unreaped or errors, record an
unresolved cleanup failure, not success. A failed stop is not permission
to signal by name or fabricate a replacement handle. If body fails
before proof/state baselines are established, final isolation still
runs and any established individual baseline may be checked separately;
mark unestablished baseline explicitly and do not invent empty or
already-verified state. Incomplete baseline/failed recheck invalidates
accepted evidence. Cancellation/base exceptions retain the same
independent cleanup obligation before rethrowing/aggregating.

Preserve primary case/assertion failure alongside every cleanup failure.
If there is no cleanup failure, primary failure must remain the primary,
not get silently replaced. If cleanup has additional failures, aggregate
primary + every stop/poll/state/isolation failure (sanitized phase/role
and exception classes only in externally shared report; raw local
diagnostics retained locally). Without any primary but with a cleanup
failure, fail closed. The future source-only draft must remain disabled;
source review is not cleanup execution.

## Deferred acceptance and publication ordering

Construct intended capture bytes in memory or an explicitly unaccepted
private staging buffer while verifying the body. Use the exact same
intended encoding/JSON ordering/indent/newline, compute the receipt
capture hash directly from those pending bytes, and prepare receipt
bytes without reading an accepted output file. The original raw
capture/receipt shapes should remain exact for retained scopes or be
explicitly distinguished for the new H2 setup fixture; never relabel
historical receipts. The selected fixture provider emits exactly its
two test-only setup diagnostics; keep those independent inner checks
rather than silently ignoring unknown stderr.

An accepted output may be published only after all of these succeed:
(1) full original source/build/reference and real 459-frame/immutable
state body guards, (2) receipt-qualified inner body result and inner
owned-child drain, (3) provider/producer actual return and independently
successful outer stop/poll reap checks, (4) final isolation and exact
proof/state rechecks after drain, (5) no primary or cleanup failures.
Before final cleanup, do not write accepted capture or accepted receipt.
A successful-looking provider marker, inner summary or candidate bytes
does not bypass drain/recheck/primary-failure gates.

Publication itself must not create a misleading accepted pair if an
output write fails: use private own temporary staging for the exact byte
pair, publish only after authorization/cleanup, reject preexisting
accepted files or avoid overwrite, and keep receipt as final acceptance
marker if paths cannot be committed atomically. A separately approved
atomic directory staging protocol could provide stronger pair visibility;
do not claim atomic pair publication without source and separate proof.
Any partial write must remain unaccepted, with the failure surfaced and
only newly owned staging artifacts eligible for cleanup. Never overwrite
frozen prior receipts. No publication after a primary or aggregation
failure, and no accepted result when output publication itself fails.

## Static expected outcomes matrix (unexecuted)

| Case | Owned drain | Final checks | Accepted output |
| --- | --- | --- | --- |
| valid body, all stops and checks pass | both registered handles terminal | isolation + proof + state pass independently | eligible only after cleanup and complete publication |
| producer Popen fails | no returned producer/provider; do not invent handle | isolation attempted, unavailable baselines explicitly refused | none |
| returned producer fails READY or PID assertion | producer visited despite primary failure | all available checks independently attempted | none; original primary retained |
| provider Popen fails after producer | producer visited; null provider skipped | same | none |
| provider returned then context exit/READY assertion fails | provider and producer independently visited | same | none |
| inner fixture owns child cleanup failure | inner retains its failure group; outer visits only provider/producer | independent final checks | none |
| provider stop raises / remains live | producer still attempted; unresolved cleanup retained | isolation, proof, state each attempted | none |
| proof recheck fails, state still readable | both stops already attempted | state and isolation still independently attempted | none |
| primary case failure plus several cleanup/state errors | all owned handle attempts, no early break | all possible independent checks retained | no success; retain primary plus aggregate |
| body/cleanup good but publish second output fails | drain complete | final checks were complete | no accepted matching pair/receipt; local unaccepted staging only |

This is a numeric/source acceptance contract, not a run. No executed
failure injection, actual process-kill/cleanup matrix or runtime hash
comparison is claimed. Two existing source-only entry guards plus the
new outer adapter refusal must remain visibly disabled.

## Deadline and exact policy nonregression

Independently checked exact earlier PR150 deadline model/observations at
prior head17688705:

- model Git blob 0843f4618b6b6386a060906c6823f29b6a1e6a4a, SHA256
  638d50de85ec4ec61e90b355faf719a5083a28c070d80247f7fbe9b4da1970a6;
- unexecuted schedule Git blob 504c794a8d99680dd134576780bbf79c3a6b5714,
  SHA256 a894fbe9e0d850ca3b77f0697b3511dfea36e7d8322208e618ec341955bab7ff;
- static source receipt Git blob b33cbc7876b55720c29a125d081a4957088787d3,
  SHA256 54b3ff750a1753a7223b30c9a946667ec33a4a964afd2ef183924680b539e2b5.

All match original local text bytes, five proposed groups/41 assertions
uncompiled and unrun. Exact frozen provider
6a45d24e21d05bc840c5b267037d787dcd53a8571f6dbf80ebb3a73d415abcac
retains 13 physical accepts, 2 active, 90-second individual lifetime,
1170-second global success gate, 2ms poll quantum. Outer drain/acceptance
bookkeeping must not alter these or any 459-frame/8+35=43 immutable
proof/state guards. Actual global expiry remains a separate unexecuted
19m30s plan (12 bounded filler accepts, healthy 13th at approximately1140s).
A real owner timeout would intentionally return2/close healthy active
slot, not allow same-provider retry or publish an accepted full
acquisition. Separate future observation must measure actual monotonic
age/healthy state, owner reason, rc2 and all owned-child cleanup, not
convert a harness watchdog or cleanup exception into deadline proof.
Cleanup may itself outlast a timer; guards constrain successful owner
return, not hard physical wall preemption.

No actual H2 OS setup failure, socket behavior, current synchronization,
authority, new score or compiler result follows from this source-only
review. Keep previous #138/#143 exact receipts and equality discrepancy
frozen; no binary substitution or equality waiver.

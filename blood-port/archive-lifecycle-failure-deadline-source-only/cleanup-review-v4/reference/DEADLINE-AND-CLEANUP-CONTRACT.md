# BK005 / PR150 cleanup correction: deadline and drain contract (source only)

Architect review #150 comment 8141183178; current main
12ebaa227fa748b1707a8ee31d8bc90e9ebab33c; prior reviewed source-only
head 627d6500; prior exact provider dependency #143
15b0559d9adaf61dab7cd998f84fc6442b7655fa. This review does not alter,
import, compile or execute either driver, any provider, either old PR,
or the scheduler. No native test, socket, actual global expiry,
public endpoint or clock substitution was performed.

## Deadline and evidence preservation

Read exact PR150/deadline files from prior reviewed head and checked
their bytes, Git blob and SHA256 against the local original source-only
proposal. All three are identical; the cleanup correction has no need
to edit them.

| File | Git blob | SHA256 |
| --- | --- | --- |
| deadline_numeric_model_tests.blood | 0843f4618b6b6386a060906c6823f29b6a1e6a4a | 638d50de85ec4ec61e90b355faf719a5083a28c070d80247f7fbe9b4da1970a6 |
| UNEXECUTED-ACTUAL-1170S.md | 504c794a8d99680dd134576780bbf79c3a6b5714 | a894fbe9e0d850ca3b77f0697b3511dfea36e7d8322208e618ec341955bab7ff |
| STATIC-SOURCE-CHECK.json | b33cbc7876b55720c29a125d081a4957088787d3 | 54b3ff750a1753a7223b30c9a946667ec33a4a964afd2ef183924680b539e2b5 |

Exact frozen provider source SHA256
6a45d24e21d05bc840c5b267037d787dcd53a8571f6dbf80ebb3a73d415abcac.
Unchanged fixed limits: global service-loop 1,170,000,000,000 ns,
slot 90,000,000,000 ns, poll quantum 2,000,000 ns, 13 physical accepts,
two active slots. Static source read confirms the real monotonic
run-start, three pre-poll global checks, two capped poll decisions,
and both final marker checks. The prior numerical model's five
groups/41 assertions remain proposed and **uncompiled/unrun**; its
receipt flags compiler_run, pure_test_execution, native_build,
socket_execution, actual_global_elapsed_crossing remain false.

The separate proposed 19m30s real schedule remains unexecuted: twelve
finite filler accepts at target95s cadence (15s active /80s empty),
then the 13th healthy configured reader at approximately1140s. At
actual global expiry, a healthy own-slot age about30s is below90s.
No shortened cap, substitute Clock, new route or synthetic elapsed
proof. A host watchdog is a safety cleanup boundary, not the owner
deadline and not evidence that actual 1170s elapsed. Any future
actual test needs explicit separate review; no long or duplicate
prior runtime run is approved here.

Global expiry is intentionally owner-wide, distinct from reader-local
failure. If actually exercised later, it should return2 and close the
healthy slot; no false rc0/final successful completion. The healthy
reader's exact prior locator response is only a partial exchange,
not a full 146-frame acquisition. A future retry needs a new owner
epoch from re-verified archived state; not the ended provider.
The 90s real individual expiry in PR143 is separate historical
evidence. Numerical elapsed policy is not observed global shutdown
or hard wall preemption of logging/storage/OS scheduling/cleanup.

## Exception and ownership defect in prior driver

Prior draft `_run_owned_cases.launch` constructs a child with Popen
inside output-file context managers, then executes PID uniqueness
assertions before appending a child record. If either validation
fails, or a context exits with an exception before registration,
a successfully spawned child can escape its local cleanup ledger.
Cleanup must retain ownership immediately: create metadata before
launch if useful, append/update the fresh Popen handle as the first
post-success action inside its output context, before context exit
or any PID/assertion validation. The previous-peer uniqueness
comparison must exclude the newly registered object itself, not
weaken existing PID assertions or reject the object merely against
itself. Use exact object identity/owned process handle for drain,
not a PID rule that forgets the newer child when an older historical
PID is reused. Failed Popen has no returned handle and must not
invent an owner.

Prior finally loop `for child in owned: stop(child["proc"])` followed
by check() short-circuits if one stop raises. Proposed source-only
correction must make every successfully returned Popen independently
eligible for its one owned stop/drain attempt, including children
already waited and those rejected by validation. A cleanup error
must not skip later handles or the final isolation check. Record
all failures while draining; preserve the original primary body
failure (if present) as explicit cause/context in addition to
cleanup failures. Fail closed even if all fixture assertion checks
and provider rc0 would have otherwise succeeded. No successful
aggregate receipt may escape a cleanup failure.

A stop success should mean the already-exited handle was reaped or
the bounded owned stop/wait completed. If a stop/poll/wait fails or
an actual owning handle remains live, record unresolved cleanup,
not a claim it was reaped. No blind replacement with numeric PID,
kill-by-name, unrelated process, unbounded retry, or clearing the
ledger on failed assertion. Keep raw exception messages/paths/data
local; share sanitized phase, case index/role, exception class and
failure count only. The aggregate can preserve local original
exception causality without exposing sensitive raw log details.
A cancellation/base exception during cleanup is not permission to
skip the remaining owned handles; drain independently, then
propagate/fail closed with aggregate diagnostics.

## Static expected failure aggregation contract (not executed)

| Future reviewed case | Original body result | Drain expected | Final result |
| --- | --- | --- | --- |
| all valid, no cleanup issue | candidate success | every owned handle stopped/reaped; final isolation check attempted and passes | eligible for later independent verified receipt only |
| Popen fails before returning | failure | all earlier returned handles still visited; final check attempted | preserve primary failure |
| successful Popen then file-context exit or PID assertion fails | failure | fresh and earlier owned handles all visited; comparison only against previous entries/provider/producer | preserve primary failure, no success |
| first stop raises, later stops succeed | candidate success or failure | attempt every remaining exact handle; final check attempted | aggregate failure, no normal result |
| multiple stop/poll failures and final isolation failure | any | no early break; retain all phase/handle failures | aggregate all, preserve primary if present |
| body fails and no cleanup error | primary failure | stop all handles, then final check | rethrow/retain original primary, not suppress it |
| body succeeds but final isolation check fails | candidate success | all handles visited, check failure retained | no verified receipt |
| cleanup receives cancellation/BaseException | any | record, still drain the remaining owned handles and final check, then propagate | no success/continuation claim |

This is an expected contract for source review. It does not require
actually spawning processes, opening sockets, importing the disabled
drivers, altering verification flags, testing cleanup failures on
machine resources, or compiling a deadline model. Both source-only
entry guards must remain false and the standalone refusal must
remain; the existing fixed 13/2/90/1170 policy and immutable state
boundaries are not affected by registration/drain bookkeeping.

## Distinct outer ownership boundary

The original frozen `archive-live-on-demand-peer/verify_live.py`
outer caller owns its producer and provider; the inner PR150 draft
owns the requester/filler children it launches. Local zero-byte probe
uses a scoped socket context, not a Popen child. Do not double-stop
outer-owned producer/provider from the inner ledger. A separate
future reviewed activation wrapper must also independently drain
its own outer handles and final isolation check: the old frozen
outer `finally:stop(c);stop(s);check()` can itself short-circuit if
its first stop raises. This correction does not edit it or claim
the whole nested harness is already cleanup-proof. Any required
future wrapper correction remains source-only pending distinct review.

The actual global schedule requires successful owned-handle drain
as an independent acceptance condition in addition to real owner
reason/age, actual healthy peer closure, no full success, exact
provider return2, all43 unchanged files, and no public/current
authority. A cleanup failure invalidates any future verification
claim regardless of observed owner deadline or transport marker;
the source-only correction does not prove any actual elapsed event.

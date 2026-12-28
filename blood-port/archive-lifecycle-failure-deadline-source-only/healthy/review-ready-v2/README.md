# BK005 review-ready V2: separate TEST-ONLY H2 setup fixture source

Assignment BK-IVY-RECONCILE-005. Exact immutable parent PR143 head 15b0559d9adaf61dab7cd998f84fc6442b7655fa, assigned main d6e6547431d3c49d009d0f05ce8fae71d0d38229, pinned Rust 2607c4629fe3eddad4e957247c6955358fc96e04. Architect #143 comment 8140416618 and #138 acknowledgments 8140757968 / 8140772513 permit continuation of source-only scope, not new native compile or socket execution. This is a review-ready proposed test stage, NOT actual executed runtime evidence. The original PR138/143 and prior BK005 source-only V1 proposal remain untouched. The default provider is unchanged.

## Exact source-only variant

Pinned published provider source SHA256 6a45d24e21d05bc840c5b267037d787dcd53a8571f6dbf80ebb3a73d415abcac, original 386-file stage ledger SHA010d2d8a4024e84cd163e8efadf40492bd72c1637a44739f1c1b9311c416eb7a. All 386 baseline paths were independently rehashed before and after replay. The only fixture-stage changed path is smt-live-client/peer_service.blood. Its patch has two exact parts: a separate private TEST-ONLY wrapper before serve_on_demand and a single substitution for the original H2Socket.accept call inside the unchanged provider catch. It has no default code integration, runtime flag, environment switch, package cap change, or production limit change.

Only physical accepted index 1 uses the modeled typed error. The wrapper linearly consumes the actually owned accepted local probe fd via the existing close_quiet function, emits a fixed TEST-ONLY diagnostic, and raises a synthetic typed FetchError.Network. For every other index it calls the original H2Socket.accept directly. V2 adds the explicit marker in the fixture wrapper only; the default provider's original catch and diagnostic are unchanged. Stdio is already within the parent provider's supplied scope. The fixture marker records language-level ownership consumption, not an OS-close syscall success certificate. Future independent probe observation must demonstrate EOF/reset on that actual connection and zero received bytes.

H2Socket.accept prepares an owned nonblocking FD, fresh poller and registration, before parsing H2 data. The synthetic wrapper does not call the underlying prepare_socket_io on its injected branch. Accordingly it tests actual local provider recovery from a MODELED TYPED SETUP RESULT, not an actual OS setup syscall failure, malformed H2 preface, uncontrolled descriptor exhaustion, invalid FD, or actual peer-protocol parsing failure. Pinned Rust routes H2 setup through Tonic; no original implementation parity claim for its transport internals.

The exact future expected ordered complete provider stderr lines, no filtering or suppression:

    BK005 TEST-ONLY TYPED H2 SETUP INJECTED acceptIndex=1 actualOsFailure=false actualPrepareSocketCalled=false ownedFdConsumed=true
    archive peer reader h2 setup refused

The original stdout interruption must be observed independently:

    ARCHIVE PEER READER INTERRUPTED 1 reason=h2-setup pong=false idle=true requests=0 queuedResponses=0

The physical ACCEPT active=2 marker at the failed slot represents one healthy constructed slot plus the physical incoming reservation, not two ready H2 sessions. No READY, successful archive request/response marker, PROTOCOL accepted=true or positive CLOSED for index 1.

## Exact future acceptance contract (NOT EXECUTED)

1. Healthy accept index 0 reader17/protocol11 uses the original full-held QA reader. Both actual provider READY and the client's private bounded barrier must be observed before probe index 1 is launched.
2. Exactly one owned zero-byte raw TCP loopback probe accepts index 1, observes EOF/reset with no bytes, the test-only diagnostic and unchanged catch diagnostic, and the exact h2-setup interruption. Prove original 43 physical proof/state files unchanged while healthy 0 remains authorized and not terminal.
3. Release only the owned healthy barrier after all fault markers. Healthy 0 must finish exact 146 original application frames, comparison to independent archive reference on client AND provider, and actual OK/rc0, not just local provider close.
4. Fresh separate original full reader index 2 protocol10/id18 succeeds with exact 146 and OK on that same still-running provider. This demonstrates reconnect after failed slot, not a fresh provider.
5. Indexes 3 through 12 use ten finite existing p0 refusal cases solely to exercise the original 13 physical-accept accounting. Each actual pre-Pong InvalidArgument, no archive output, no duplicated protocol test credit. Final expected 13 distinct accept/terminal indexes, one setup interrupt, two healthy full runs (292 total frames), ten filler refusals, exact peak cap two, final provider historical CLOSED and exit0. All 43 independently pinned physical state files unchanged and no current admission/authority.

Preserve original 2 active/reserved slots, 13 physical accepts, 90-second immutable per-reader deadline, 1170-second global success budget, archive guard and all source-derived original frames. Use only the isolated local user/network/PID namespace, no public endpoint, no funds or current chain, no authority, no score. A future harness must keep raw data/logs and PIDs private and preserve full expected diagnostic bytes; no process-name kills or external PIDs. On failure close owned probe and sockets, finally release/stop only known owned child processes, reap every launched child and preserve bounded namespace cleanup. A sibling health marker alone is not proof of the full original result.

Global deadline remains owner-wide: healthy below its own 90 seconds does not justify continued successful provider service beyond global budget. The separate source-only numeric model lane checks decision boundaries, not real elapsed crossing or hard wall termination. No fake/shortened clock, no actual real 1170-second run unless separately reviewed and approved.

## Reproducible source-only overlay

The source-only staging helper requires explicit --fixture-only-source plus a fresh destination whose basename is bk005-fixture-only-h2-setup-provider-source-v2. It pins the entire original 386-file prebuild source map, applies the exact patch with zero fuzz only in that fresh copy, verifies the entire new 386-file fixture map, and rechecks the original stage untouched. Its exact source-only replay already passed. No compiler invocation or socket execution is performed by the helper. A future authorized distinct executable must be named bk005-fixture-only-h2-setup-provider, never the default provider binary or a substitute for the frozen original hash. The .blood.preview file and replayed full stage are local inspection aids, not default compilation inputs.

Only the explicit versioned patch, ledger, helper, compact source pin receipt, expected contract and these docs are review source. Do not publish or reuse raw archives, compiled binaries, local stage directories or private process logs. All future runtime conclusions remain contingent on separate architect review, one shared authorized build and independent actual QA.

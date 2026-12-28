# BK-IVY-RECONCILE-005 — lifecycle reference and source-only acceptance

**Status:** source-only review, awaiting selected-scope approval. No new
compiler, native process/socket execution, actual setup syscall error,
global elapsed crossing, public peer, current-state authority, funds or score.

Exact dependencies: [current main d6e6547](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/d6e6547431d3c49d009d0f05ce8fae71d0d38229),
[frozen PR143 head 15b0559](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/15b0559d9adaf61dab7cd998f84fc6442b7655fa),
[Rusty Kaspa v2.3.0 2607c462](https://github.com/kaspanet/rusty-kaspa/commit/2607c4629fe3eddad4e957247c6955358fc96e04).
[Architect assignment 8140416618](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/143#issuecomment-8140416618).
Latest main adds 18 unrelated paths since the earlier c10a4648 design,
all in `blood-port/headers-selected-tip-layout-native-verified/` and
`blood-port/selected-parent-order/`. No lifecycle path overlap. Its
ARCHITECT blob remains `63ead9428e040269fc74cb5c2850f28d097dcd56`.
Do not retarget or overwrite the frozen PR sources/evidence, or edit the
Grok RPC/Borsh workstream.

## Original Kaspa versus the existing restricted lab

| Boundary | Verified pinned Rust source | Frozen Blood lab |
| --- | --- | --- |
| HTTP/2 setup | [ConnectionHandler::serve](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/p2p/src/core/connection_handler.rs#L129-L156) delegates HTTP/2/gRPC serving to Tonic; returned server-level serve error panics in its spawned task. The exact transport internals are not vendored in this checkout. [Cargo.lock](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/Cargo.lock#L7319-L7344) pins Tonic 0.14.5, h2 0.4.21, Hyper 1.9.0 and Tokio 1.42.1. | Staged `pkg/http/h2/socket.blood::H2Socket.accept` invokes `pkg/http/h1/fetch.blood::prepare_socket`, then `pkg/http/h1/socket.blood::prepare_socket_io`. It owns accepted fd, sets nonblocking mode/registers fresh poller; failure closes that fd. It parses no H2 preface. Malformed bytes/EOF occur later in `poll_stream`/grpc poll, not at setup. |
| Admission/accounting | [Pending inbound guard](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/p2p/src/core/connection_handler.rs#L56-L108) is 32 pending globally / 2 per canonical IP, releases through Drop, including task abort; guard starts [after valid MessageStream request](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/p2p/src/core/connection_handler.rs#L269-L316), not after raw TCP accept. | Local one listener, maximum 2 active/reserved slots, 13 cumulative physical accepts. Each accepted index retires once. Provider setup result failure rechecks original state and consumes its terminal count without a new H2 handler. |
| Peer-local failure | [Router receive loop](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/p2p/src/core/router.rs#L230-L287) terminates its own router on error/EOF. [Router::close](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/p2p/src/core/router.rs#L533-L573) is idempotent, best-effort reject and clears only that router's flow channels; [Hub](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/p2p/src/core/hub.rs#L35-L65) removes only matching Arc. [Retry](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/p2p/src/core/connection_handler.rs#L214-L242) is configured for transport failure, not protocol errors. | Per-slot timeout, refusal/drop and typed setup failure release one slot. Shared archive binding/canonical errors remain fatal. A new configured local reader proves slot release, not Rust's autonomous peer-manager retry. |
| Owner lifecycle | [Adaptor](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/p2p/src/core/adaptor.rs#L22-L44) drop signals listener shutdown through oneshot; [explicit close](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/p2p/src/core/adaptor.rs#L87-L90) terminates peers. Original has separate [4s Version/Verack and 8s Ready](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/p2p/src/handshake.rs#L27-L76), outbound 1s connect/10s communication and TCP keepalive, [120s default receive](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/p2p/src/common.rs#L8), and [120s periodic random-nonce ping](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/v10/ping.rs#L49-L99). | **No equivalent 1,170s owner-wide elapsed budget verified in original upstream paths.** The lab's 90s per-slot, 1,170s total service-loop and 2ms poll-window caps are intentionally restricted test policy. It starts run age after READY listener, not process start. Global expiry is owner-wide return2 and owned cleanup; it is not sibling isolation. |
| Protocol breadth | [FlowContext::initialize_connection](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/flow_context.rs#L756-L848) advertises 11, applies 10 or >=11; original 40 MiB decoded gRPC messages, compression, real consensus-backed header flows. | Exact synthetic fixed IDs17/18, versions10/11, dedicated agent/network/challenge and read-only historical corpus; 262144-byte envelopes, max stream1 and 4194304-byte H2 cap, 40 requests, 24-header chunks and max8 body replies. No general handshake, consensus, live network or numeric-limit parity. |

Full original-source blob/digest table:
[PINNED-REFERENCE-CONTRACT.json](PINNED-REFERENCE-CONTRACT.json),
SHA-256 `e4541479a2423ed4049e72e4dc81714fabc864ff45808c334301890e8e41abb5`.
The exact frozen [provider failure patch](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/15b0559d9adaf61dab7cd998f84fc6442b7655fa/blood-port/archive-reader-failure-isolation/provider-failure-isolation.patch),
[final deadline patch](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/15b0559d9adaf61dab7cd998f84fc6442b7655fa/blood-port/archive-reader-failure-isolation/qa-deadline-review/provider-final-deadline.patch),
and [386-path peer ledger](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/15b0559d9adaf61dab7cd998f84fc6442b7655fa/blood-port/archive-reader-failure-isolation/qa-deadline-review/PEER-DEADLINE-CANDIDATE-SHA256.json)
bind staged provider SHA-256 `6a45d24e21d05bc840c5b267037d787dcd53a8571f6dbf80ebb3a73d415abcac`.
Original proof/state owner guards stay in `complete/peer_view.blood`,
canonical archive read path in `complete/on_demand.blood`, and handler
failure/closure path in pinned grpc and H2 transport.

## Selected source-only fixture plan and expected outcome

The current immutable proposal ZIP hashes to
`a7ea0beac6de7476fb3f158cb562360a915855008e70f47ac690ea6f3f8f0199`.
All 19 data files in its manifest were independently rehashed, and
all expected-case JSON results remain explicitly unexecuted. See
[CURRENT-SOURCE-ONLY-REVIEW.json](CURRENT-SOURCE-ONLY-REVIEW.json) for
current main overlap and the stage-only byte comparison.

**Typed setup result, not actual OS failure.** The proposed
`healthy/TEST-ONLY-h2-setup-fixture.patch` (SHA-256
`af869e55eb38ca9317a5822b9cc9b617ef09957937ea205c4a1de77a5e8d7484`)
adds one private fixture-only wrapper and replaces one accept call
in a new disposable stage. Physical accept index 1 consumes/closes
its actual owned fd exactly once and returns a modeled typed
`http.FetchError.Network`; every other accept calls original
`H2Socket.accept`. Removing the wrapper and restoring that call yields
the exact frozen source byte-for-byte. Only one of 386 staged paths changes,
preview SHA-256 `fc0f06257daf4fb3920bb101ec95540e3881f53a168e7405cb21a4a11fbaa4d3`,
new stage ledger `a7ba479acc624ceed4e3d853c78298cf0c61fddcdff9ebebde8cf8f50859fcdf`.
No production source, endpoint, clock, capability or runtime switch is added.
Compiler acceptance and real owner behavior are pending.

The selected setup roster is exact: healthy configured reader17/v11 READY
and held; second zero-byte own local TCP probe sees EOF/reset and actual
provider `reason=h2-setup` terminal (no READY, archive output or successful
reader marker); held reader completes **146** original events and OK status;
fresh reader18/v10 to the same uninterrupted owner completes **146**;
ten prior p0 refusals account for remaining accepted indices, not new parity
cases. Total 13 unique accepts/terminals, <=2 active/reserved, 292 exact
archive events, 459 original producer events, all 43 proof/state files
unchanged (8 proof/35 state). Both successful archive reads must independently
match the prior 26 requests/120 replies, 112 headers, 5 ACKs, 108 bodies.
Final provider success requires actual rc0, not a log marker.
A standard HTTP/1.1-to-H2 wrong-protocol connection is an optional separately
reviewed **later parser/drop** case; it cannot prove H2 setup failure.
Do not consume unrelated resources, fabricate invalid FD, or touch public
endpoints to manufacture setup errors.

**Global elapsed boundary, not a real-time result.** The selected
`reference/DEADLINE-DESIGN.md` is a proposed typed/pure decision model
only. At global cap−1 with healthy slot age below 90s, an eligible bounded
poll may run with one ns remaining; at cap and cap+1 global expiration
must win even over simultaneous slot expiry. Idle waits clip to remaining
global budget; normal final completion valid only strictly before cap.
A future implementation must preserve both existing fixed constants,
physical monotonic poll deadlines, service owner rechecks and fatal
archive errors. No shortened production timeout, synthetic elapsed
value passed into real connection, clock substitution, or unreviewed
19m30s runtime is part of selected proposal.

If architect later explicitly approves an actual unshortened global
crossing, require healthy READY, actual provider elapsed >=1170s at
global guard and actual healthy individual age <90s there, owner exit2,
owned listener/all slots closed, held healthy no false full/OK, no
same-expired-owner reconnect, exact 43 retained file hashes unchanged.
Any retry is a separately verified fresh owner. A watchdog kill or a
generic nonzero result without the exact global-boundary observation
does not pass. A pre/post-marker success guard does not prove hard wall
preemption of synchronous I/O or deferred cleanup.

Existing prior PR138/143 malformed pre-Pong, malformed post-Pong,
drop-after-locator and actual 90s slot-expiry receipts remain separate.
No duplicate old matrices or any heavy release command in this review.
Selected-scope instruction, exact source ledger, complete affected
check/lint, one reviewed build/run, independent receipt and owned-child
cleanup are future approval gates. No actual result yet.

### Review-ready V2 setup instrumentation (separate source-only variant)

The immutable original proposal above remains V1 and unexecuted. The
new `healthy/review-ready-v2/` variant adds one constant diagnostic to
its private fixture-only wrapper **after** consuming the selected owned
probe fd and before the synthetic typed error. Its extra `Stdio` need is
already present on the existing provider owner; no default or package
capability expansion. Exact V2 patch SHA-256
`6105d1ed038c81f95cf1c569668e323f1b7276411fe1cfef8c17e2a0f3720eb3`,
preview `aa2239997bf6f037f20f30e13009f85683f9b67ebe7a5785b1b29d956d370acc`,
386-path ledger `53c28d66ef7c67f90da61bf333150b0e5efd90d31d22a33da4c0319b135615fe`.
Independent read-only exact patch check and all 386 staged hashes match in
[V2-FIXTURE-SOURCE-REVIEW.json](V2-FIXTURE-SOURCE-REVIEW.json). No compile
or socket launch.

If V2 is selected, the actual full provider stderr expectation has two
fixed ordered lines, not the older V1 single-line contract:

```
BK005 TEST-ONLY TYPED H2 SETUP INJECTED acceptIndex=1 actualOsFailure=false actualPrepareSocketCalled=false ownedFdConsumed=true
archive peer reader h2 setup refused
```

The first explicitly disclaims underlying OS setup failure and confirms
the modeled error path; it cannot by itself prove remote closure
(`close_quiet` consumes its fd, but the independent probe must observe
actual EOF/reset), healthy acquisition or original library failure cleanup.
No extra diagnostics suppressed. The setup roster, source generation guards,
caps and reference hashes remain unchanged; the two variants and all older
PR evidence must never be relabelled or mixed.

# Sparse two-source native crash/restart and route epoch (source-only)

This bounded archive-only Blood 0.0.22 module composes the prior verified
parallel downloader and prior recorded candidate qualification grammar with
a distinct immutable sparse receive checkpoint. No live public peer,
production routing/current consensus/UTXO admission, wallet, signing,
mining or broadcasting. Original Custom450 Devnet history is explicit
skip-PoW archival source. All actual connections use literal localhost
and a private Linux user/PID/network namespace, two independently verified
native history servers plus a separate local discovery seed.

## Initial sparse acquisition

The requester is given only discovery seed port and independently verified
original local211 data. Actual v10 seed exchange learns both allowed
localhost endpoints. Each endpoint separately authenticates its dedicated
lab Version identity and matching Ping/Pong, then supplies the exact original
selected/score locator and canonical header graph. Dedicated lab identities
are not cryptographic peer identity. The receiver mechanically validates
both actual qualification transcripts with the frozen candidate grammar,
checks complete canonical graph equality, issues concurrent disjoint
old-epoch routes802 (A indices0..7) and803 (B indices8..15), reads B's eight
bodies first, then only the first three of A. Eleven checked bodies are
present, but only first three contiguous ordered. Route802 remains
outstanding with five missing, route803 is complete; both sockets remain
open while the recorded checkpoint is durably committed and reopened.

The separate bounded format is an immutable `KBDSPJ01` object with exact
local source, seed/protocol/response/freshness and dedicated lab IDs/nonces,
61 direction-and-source tagged canonical application observations plus
internal SHA256. The fixed72-byte `KBDSPP01` active pointer binds the full
object digest and checksum; old stable storage/no-follow file primitives
are reused but no changes are made to previous sequential candidate or
joint state packages. Physical two-file generation is independently
recreated by the test from original source/protobuf and observed seed port.
This is one immutable generation for the bounded scenario, not a general
multiwriter or repeated-update journal. No current state writes.

The previous actual receipt by itself does not establish durable live
authority. Cold replay verifies the external expected digest, pointer,
full object checksum, metadata policy, both complete qualification
grammars, exact issued peer route/response/indices, canonical body hashes
and sparse bitmap. Its opaque RecordedSparse declares no live receive,
no consensus/state authority and cannot mint ScheduledEvidence/Acquired.

## Actual fresh resume

A separate native process must verify the complete recorded object against
independently authenticated local source before any socket. It obtains
another actual v11 discovery response with fresh challenge, checks the
same two independently learned candidate ports, opens fresh archive
connections with distinct new challenges, and requalifies both complete
selected/score/header graphs against the persisted graph. Each stored
sparse body is rechecked. The old route803 stays complete and crash-retired
802 is never reused. New body epoch850 onwards issues A's exact five-index
missing suffix3..7 and B's unseen16..23 concurrently; thereafter only unseen
indices are requested. B's later results are buffered until gaps fill.
The final separate opaque SparseMixedEvidence binds prior recorded object,
original ordered body hash, and new peer identities/challenges plus all
old/new route-retirement tuples. Even on success this is mixed 11 previously
recorded +97 newly received, never all-live ScheduledEvidence, Acquired,
joint-state or current authority. Newly received bodies are not written to
the old immutable generation; no third attempt or general epoch rollover.

A fresh B response deliberately using old route803 while its new route851 is
active is rejected as stale before any new body is accepted. Other controls
include wrong expected hash, corrupt pointer/object, rehashed wrong old
route, wrong source ID, duplicate body, invalid previously recorded address
response, and actual fresh duplicate-address metadata. All old candidate
files and both independent sealed archive stores remain unchanged.

Reference: pinned Rust v2.3.0 `protocol/flows/src/v10/blockrelay/flow.rs`,
`protocol/flows/src/ibd/negotiate.rs`, `protocol/flows/src/v10/address.rs`,
`protocol/p2p/proto/{messages,p2p}.proto`. Recorded sparse object, route
epoch and mixed proof boundary are Blood-specific bounded composition, not
production Rust address or sync parity.

## Reproduction

Use `test.sh` with verified absolute Blood compiler, pinned LLVM19
environment, fresh scratch and Linux private user/PID/network namespace.
It regenerates independent original public archive/protobuf schedule
and sparse physical oracle, exact staged Blood sources, compiler check/lint,
native/VM tests, privacy denials, source absence checks and actual native
role transfers/kill/restart. Prior source-only parallel/failover modules
require no withheld raw captures; no new raw/compressed observed capture
or executable supplied. Previous report/hash alone cannot reverify the
actual receipt; rerun the native script to create independently verified
new local captures.

## Verified actual sparse crash/restart result

Independent native archive readers A PID2190 and B PID2651 each received and
verified the original459 upstream proof/trusted/UTXO/SMT/ordinary messages,
with identical original archive identity
`de3ac3085990084ee893028a8a03fa568cb4cc876ea64dd8ad937c07553d4778`,
422-state root `7524f943ed2312e2395236e0b86ce33a59ba7b225a71650a554f0e2f6ea693c1`,
and exact proof/depth/virtual and 43 physical state/proof files each (86
identical and unchanged across all connections).

| Actual case | Seed PID → fresh PID | Stable old object | Fresh result |
|---|---|---|---|
| Full | 3112 → 3225 | 11 recorded, ordered3; old route802 still pending | 97 newly received, 108 ordered, 216 tx; mixed only |
| Stale epoch | 3509 → 3615 | 11 recorded, ordered3; old route802 still pending | old route803 on new B route851 refused; 0 newly accepted |

Both seeds were truly SIGKILLed after independent exactly matching stable
two-file commit. Each actual A sender emitted eight body responses while the
seed consumed only three (five explicitly unread); each B emitted and seed
consumed eight. Each of the two immutable objects is 118,333 bytes plus
72-byte pointer; full object
`2ae255bbef7d72f4887a0803e40ba59b9c5506bf623cbf7f9fc698d8f6073516`;
stale-test object
`30f2662630973a19cc2ddbefe1ff32a34fe2f6c9b987410e193d9d916a432e67`.
Each stores exact61 actual direction/source-tagged application observations.
Fresh successful process received only the missing suffix and remaining
indices (49 new A bodies, 48 new B bodies), exact original graph
`5601b846d9ddbf2197cd261f6c93575fdca9dc523e5685d6e56b2a09f4902538`,
body digest `f23d2edcb302856bfbc42273d73339128aabc01f4852758bfc982662c6f0be9f`,
mixed route commitment
`633d85fa79ea595e4f6f7dd0e80ce3f131e765ba03b76aa907ab012d63ad6a91`.
15 old/new retired routes, peak2 concurrent outstanding; fresh850 A3..7
and851 B16..23 issued before receipt; B accepted8 while cursor3, then A
accepted5 to release ordered24. Stale test B first body substituted old
route803, refused immediately; A's five emitted fresh suffix responses
were unread, not accepted.

Five actual native discovery exchanges (two v10 seeds, three v11 fresh
including duplicate metadata), eight actual native original archive
connections and two actual SIGKILLs. All receiver-read and sender-emitted
application bytes were checked against independent original protobuf oracle
and corresponding native role logs, including deliberately unread responses.
Seven actual separate local bad-pin, bad-pointer, corrupt-object, rehashed
wrong-route, wrong-source, duplicate-body and invalid-recorded-address
controls refused before any discovery/archive dial. The actual valid-cold
duplicate fresh address response refused before archive dial as well.
Every respective two-file sparse generation remained byte-identical on
resume or negative test; neither current nor joint-state authority minted.

Final native and VM tests6/6 each, six external privacy/type/issuer
denials, both role check/lint passed (inherited advice only requester),
strict405 staged source pins reproduced. Original verified upstream producer
binary reused checksum-identical; new archive/requester/discovery roles
built from exact staged source. Both requester and discovery inputs/binaries
checked absent171 prior significant upstream envelopes,130 prior on-demand
responses and108 full original future body payloads.

Withheld private actual capture SHA-256:
`c51f5e027886f8878abab4b272d9c9a5345c1f0a16e2afc7951c276f4a24398f`.
No raw/compressed observed capture included in this source-only publication.
`ORACLE.json` is independent original source expected descriptors/hashes,
not observed traffic. The prior verified report/hash alone cannot prove
actual traffic; run `test.sh` to regenerate and verify new local native
sender/receiver captures against the pinned original source.

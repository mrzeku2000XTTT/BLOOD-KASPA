# Two-source concurrent outstanding body scheduling (source-only)

This bounded Blood 0.0.22 native archive-only milestone demonstrates two
independent verified native archive peers serving disjoint routed batches.
No public peer, production address routing, current block/UTXO admission,
wallet, signing, mining or broadcasting. The lab runs literal localhost
endpoints in a Linux private user/PID/network namespace. Dedicated peer
Version labels and Ping/Pong challenges are lab identities, not cryptographic
identity authentication. The original Custom450 Devnet archive is explicitly
skip-PoW, historical and not current Testnet-10.

The requester is given two distinct isolated endpoint ports and the exact
original local211 source (no future expected locator/header/body payloads).
It independently negotiates the actual selected locator, score locator
and canonical header graph from each peer. Both must yield the same point,
known/high, counts, canonical headers, exact direct ancestry graph and lab
identity/challenge. Both independently launched archive peers must first
receive the actual original459 proof/trusted/UTXO/SMT/ordinary messages and
verify the same sealed original depth/virtual/state roots; the sender
serializes requested bodies from its verified retained History, not a
preloaded response fixture. Their 86 state/proof files stay unchanged.

## Bounded schedule

One outstanding route per actual source, at most two concurrent outstanding
requests in the requester. `issue` assigns disjoint consecutive ranges of up
to eight dependency-ordered original missing bodies and monotonic request IDs.
The requester sends both actual field10 messages before receiving either
response and deliberately processes B's later range first. A sparse buffer
holds verified canonical blocks, exact transaction identities/full hashes and
Merkle commitments; the contiguous ordered cursor advances only as all earlier
slots fill. The test is asynchronous outstanding application work, not a
claim of parallel CPU execution or live consensus acceptance.

A response is bound to the specific actual channel identifier and active
route, exact field2 shape and canonical expected header/body at the next
index. Completed routes retire permanently; stale/unknown/cross-source routes
and already accepted bodies refuse before an ordered result can issue. The
single lab retry permits only a genuine `Unavailable` from A while receiving
a body, keeps the actual verified prefix, retires A's active route and source,
and reissues only the missing suffix with a fresh monotonic B route. It does
not re-request already received bodies or restore an unauthenticated peer. B
was already independently graph-qualified on its own actual connection.
No retry after B failure, wrong route, wrong body, duplicate or non-OK exit.
Limits:128 candidate slots,4MiB body bytes, two peer streams, one interruption,
16 retired routes. No persisted scheduler or general live multi-peer router.

`ScheduledEvidence` is a distinct opaque structural acquisition type. Only
private finish after complete ordered body/graph checks and OK surviving
stream trailers can issue it. Read-only scheduled body/header accessors do
not grant current state. Its exact original ordered body digest and separate
schedule-retirement commitment bind the validated graph, dedicated role ID
and observed nonce for each source, and chronological retirement tuples; no current
admission or archival state application is granted by this networking step.

Negative control server overlays act only after serialization of original
verified History: duplicate response, retired response-route substituted on
new body, and response on B carrying A's still-outstanding route. On refused
cases there may be queued actual sender responses the requester never
consumes; verifier distinguishes both logs and checks consumed exact prefix.
No negative payload installs state or mints structural evidence.

Reference paths in pinned Rust v2.3.0: `protocol/flows/src/v10/blockrelay/flow.rs`
and `protocol/p2p/proto/{messages,p2p}.proto`. The exact per-source route,
bounded buffering and ordering policies here are Blood-specific composition;
not yet full Rust relay routing, timeout or production transport parity.

## Reproduction

`test.sh` independently regenerates original public archive/protobuf and
schedule digest oracle, exact staged source and native executables, compiler
check/lint, native/VM tests, privacy probes, absence checks and actual local
native roles. Supply absolute pinned `BLOOD`, LLVM19 environment and fresh
scratch. Requires Linux private user/PID/network namespace support. The
source-only prior failover package is used for exact staging but neither its
withheld raw capture nor any new raw capture is required for a rerun.
No compiled executables, raw or compressed actual capture are published.
Historical summary and withheld SHA cannot independently reverify prior
actual traffic; rerun the test to regenerate verified actual local receipts.

## Actual native verified results

Two separately launched archive peers A PID1866 and B PID2327 each received
the original459 actual upstream proof/trusted/UTXO/SMT/ordinary messages,
verified the same independent original archive identity
`de3ac3085990084ee893028a8a03fa568cb4cc876ea64dd8ad937c07553d4778`,
422-state root `7524f943ed2312e2395236e0b86ce33a59ba7b225a71650a554f0e2f6ea693c1`,
proof/depth/virtual commitment and each exact43 physical files (86 identical
and unchanged). Actual requester independently qualified both role-specific
lab identities and separate challenges across ten real archive connections.
Each source independently delivered the same112-header set (4 local echoes),
yielding 108 missing structural body identities; source row319 is outside the scoped
high320 ancestry. No full chronological state is asserted by this scheduler.

| Actual requester case | A body request/reply | B body request/reply | Unique accepted/ordered | Outcome |
|---|---:|---:|---:|---|
| Full PID2788 | 7/56 | 7/52 | 108/108 | 14 retired routes, 216 tx, peak2 outstanding |
| Retry PID3091 | 1/3 | 14/105 | 108/108 | A unavailable, missing suffix only, 15 retired routes, 216 tx |
| Duplicate PID3395 | 1/8 emitted, 0 read | 1/2 | 1/0 | duplicate first B body refused; no candidate |
| Stale PID3482 | 2/16 emitted, 8 read | 2/9 | 16/16 | old retired route803 on B expected805 refused |
| Wrong peer PID3601 | 1/8 emitted, 0 read | 1/1 | 0/0 | B response route802 belongs to still-active A; refused |

Counts exclude12 locator/header/score qualification requests and12 replies
per source, which were also exactly checked. Every actual sender request and
emitted response was independently decoded with pinned official protobuf
schema and compared to the original archive oracle and actual requester
wire log. On three negative cases A emitted eight valid extra queued
responses the requester intentionally did not read; these are accounted for
separately, never accepted. Duplicate same endpoint CLI refused before any
dial. Both actual positive results independently match canonical graph
`5601b846d9ddbf2197cd261f6c93575fdca9dc523e5685d6e56b2a09f4902538`
and original body/transaction commitment
`f23d2edcb302856bfbc42273d73339128aabc01f4852758bfc982662c6f0be9f`.
Full route digest `ff5e0e6f9b467bdef27a2fe709e457ccb21ba6d94b89ca38b36a32e321053541`;
retry route digest `089fba76890877eff68d1586c57100e39e7bc2936b4c29fd00aa04a748321be1`.
Both bind the actual confirmed dedicated IDs/nonces and exact retirement
order; A and B send both first requests before receipt, B's eight bodies
accepted while ordered cursor remains0 then A releases the ordered16. On
retry B first accepts8, A accepts3, cursor3, new route804 only indices3..7,
then cursor16. All subsequent original bodies are disjoint.

Native and VM5/5 each, four external privacy/issuer/type denial probes,
both role compiler checks and lint passed (inherited advice only for
requester), strict394 staged file pins. Unrelated address/discovery modules
intentionally removed from this explicit two-peer role rather than test
unwired functionality. Requester and native original verified archive
sender inputs checked absent171 prior significant upstream envelopes,
130 prior on-demand responses and108 full original remote body payloads.
Upstream producer reused checksum-identical previous verified binary.

Withheld private actual capture SHA-256
`7864dd553e30a6f2d098bd950677f164354a579425884b496e16492ac8d4e858`.
The raw local capture is not published; `VERIFICATION.json` records the
actual previous run, and `ORACLE.json` contains independently derived
inspectable expected event descriptors/hashes and schedule transitions (no
raw observed capture). Run `test.sh` to reproduce and independently verify
new actual local sender/receiver observations. No public peers/current
state admission, no state application or identity-authentication claim.

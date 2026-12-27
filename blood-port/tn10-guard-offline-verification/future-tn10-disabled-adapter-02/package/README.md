# Disabled Blood TN10 capture-only adapter: source-entry proposal

**Uncompiled source-only proposal. No transport, endpoint selection, external interaction, capability, capture, verifier run, status/import, or DB mutation.** This tiny separate package does not change existing clients. Its only public entry exits code 3 unconditionally; no command-line values or environment can activate it. The private prospective helpers are merely shape code, not an authorization or complete packet filter. This package is intentionally not a deployed tool.

## Existing source replacement boundary

Pinned existing source (relative to hydrated blood-port):
- `peer-pruning-wire-sync/app/client.blood` SHA256 `1eb0e1e8...d37`: reuse only typed envelope encode/decode patterns, exact stream path, channel lifecycle pattern, and early peer close pattern. Never call its `normal`, `denial`, `run_pruning`, `exchange_pruning`. The existing normal path asserts singleton genesis, manufactures no new evidence, requests UTXO and SMT; raw `data` bypasses a send guard and can reply to unbounded repeated address requests.
- `peer-rust-reference-loopback/app/client.blood` SHA256 `adb51ca4...cc688fd5255cdd0`: use VersionInfo schema and exact keepalive codec only. Replace fixed timestamp/identity; do not call the old handshake or want_pong raw sender. Never change the old fixed literal 127.0.0.1.
- `peer-ibd-session/session/session.blood` SHA256 `2644220e...332cb6f268d105154fae12a2265b83bdce9`: reuse only `decode_locator(payload)` and reproduce existing private hash pair shape. Never call `receive_locator`, `begin_headers`, local status or consensus gates with peer claims.
- `peer-header-transport/transport/wire.blood` SHA256 `5cdfdff8...6f905cbfcc5a233be2a0520549b13e0aaf2c`: reuse typed `decode_headers_chunk`, original canonical expanded HeaderWitness checks. Existing parser allows MAX_WIRE_BYTES per nested raw header; require separate preflight bounded each nested span <=262144 **before** decoder or allocations. Same cap after canonical projection, and deduplicate witnesses before retention.
- `peer-pruning-wire-sync/core/wire.blood` SHA256 `59bab72c...d5571f41d40a03f0adff70fa8695a06eecc`: reuse private capture-only-proof semantics through a new adapter; existing start_proof/receive_proof strict WAIT120s may refuse earlier than original, and no untested timeout widening. No UTXO/SMT/query authority imports. If later raw capture allows first proof reply <=600s, implement a separate bounded parser/clock adapter with the pinned exact tests, never silently alter original tested core.
- Original confirmation remains only the original full validator in prior bounded plan. Structural proof review and Blood fixed-target check are preliminary rejection screens only, not positive authority.

Exact endpoint and external permission remain external preconditions. A literal string, flag `--approved`, a manifest, or a synthetic test lease is not owner approval. No endpoint is defaulted, selected or discovered here.

## Precise future source entry skeleton (not compiled or enabled)

All names in this block are *proposed* private integration boundaries, not an existing transport API. Implement under isolated test fixtures first. No real `Channel.open` exists in this package currently.

```text
main:
  unconditional refusal (current source above)
  FUTURE replacement possible only after independent review and explicit approval:
    external supervisor obtains exact one approved literal public TN10 IPv4:16211
    verify no aliases/DNS/seeds; scope exact endpoint/time/budget bound to one lease
    private execution environment must enforce only that TCP connect, no inbound
    reject absent/invalid/expired/used lease, alternate endpoint, missing meters,
           missing original source verifier resources/permissions, or unsafe storage
    connect once using actual native transport and exact private approval identity
    all runtime capability providers remain below the guarded owner
    on any terminal failure expire lease, close once, do not retry

CaptureOwner (private, sole transport owner):
  only one handle; no generic send/recv exposed to the caller or proof parser
  absolute_monotonic_ms = start + 900000 (checked overflow); dial <=5000
  transport_remaining = app_remaining = 67108864
  before each syscall bound requested receive length by remaining transport;
    charge actual bytes received/sent even on partials, automatic HTTP2
    preface/settings/window/ack/ping/continuation/trailers/close frames included
    cap is TCP stream payload counted at socket boundary, not IP headers/retransmits;
    if stricter external byte cap is required use independently supervised accounting
  before emitting an app payload reserve exact canonical envelope wire length;
    meter at incremental gRPC frame parser before allocation (5-byte prefix),
    reject declared oversize (>2MiB already tested limit), remaining mismatch,
    unsupported compression or incomplete declared frame, never allocate first
  all automatic P2P responses enter same private send_exact function;
  receipt records allowed raw wire/direction/route/length/pin and elapsed time
  wrong/unsolicited forbidden payloads terminate; don't retain their private bodies
  no file or DB capability in wire parser; capture spool only fresh private evidence
  compare revision of external approval and same socket each phase
  poison on first rule failure; no further application outbound; transport closure
    can write only within the remaining cap, otherwise hard-close without frames
  preserve private partial receipt, not authority

send_exact(owner, prospective_field, canonical_payload):
  check still active, time, byte budget, field exclusion and exact stage guard
  only private envelope encode + one guarded transport writer; no raw overload
  Version20: request_id=response_id=0, exactly once; current real timestamp,
    cryptographic fresh nonzero 16-byte identity, v11, TN10, no address/subnetwork;
    no tx relay; local nonmisleading user_agent, no credential
  Verack19: both IDs0 empty body exactly once, only after valid peer Version
  Ready50: both IDs0 empty body, only after both valid peer Verack + Version
  Ping16: both IDs0 one fresh nonce after valid Ready; exact returned Pong required
  Pong17: both IDs0 canonical exact nonce from current peer Ping, max16 interleaves
  Addresses1: both IDs0 empty body only after one valid empty inbound RequestAddresses6
  Locator53: both IDs0 empty body; first after Pong, second only after complete proof
  Headers45: both IDs0, exactly 72-byte body from prospective_headers(initial_locator,0/1)
  NextHeaders42: both IDs0, empty body once/range only after one bounded valid chunk
  Proof48: request_id71,response_id0, empty body exactly once after valid first
    header high canonical/fixed target and optional second completed range
  all other requests, payload shapes, routes or phase transitions refuse
  after encode verify outgoing wire once against independent expected exact bytes;
  charge app window before any write and use sole private metered transport write

recv_exact(owner, expected):
  bounded read + exact outer envelope decode; reject duplicate oneof/route,
    oversized declared nested header, invalid canonical shape and wrong phase
  correlated handshake Version/Verack may arrive concurrently: each exactly once;
    exact TN10,v11; peer agent string is self-claim, not identity attestation
  original Stage B locator54 both IDs0: 2..64 distinct hash32 entries;
    sink=first, point=last (both peer claims); singleton not useful evidence
  Stage C/D one first requested range then optional second, no arbitrary endpoints;
    BlockHeaders41 exactly one nonempty chunk per range, both IDs0,
    <=1024, canonical typed witnesses, nested/aggregate caps; no duplicate or
    contradictory header ID, require requested high appears exactly and fixed
    declared-target proof and original correct version for that header;
    emit one NextHeaders42 and require DoneHeaders43 both IDs0 empty next;
    second chunk or empty first chunk refuses; no arbitrary ancestor recursion
  proof64 request_id0,response_id71, one complete descending contiguous 251 levels,
    max8192 chunks,65536 refs,4096 unique,256KiB nested,64MiB canonical aggregate;
    original shape/no duplicate within level, identical canonical bytes across levels
    proof first <=600000ms, subsequent inactivity <=120000ms subject to absolute;
    retain smaller existing core deadline until future wrapper independently proven
  proof65 route71, empty body, exact final ordered level0 point=initial locator last;
    capture complete only with original end; absent end never infer completion
  optional final locator: point unchanged, sink can advance; missing final check
    recorded explicitly; close once, separate offline original verification
  wrong route, malformed, Reject22, cap, timeout, invalid header target or change
    in claimed proof point => terminate; no other queries or automatic fallback
```

Transport metering source is not implemented. The old exposed `grpc.Channel` API provides application frame size and queue caps; those are **not** total actual transport byte counters. A future capability-safe metered transport (or an independently enforced one-socket byte-budget provider) must be proven before dialing. Meter both automatic HTTP/2 writes and partial I/O, not just explicit P2P messages. The actor must control the real boundary before allocation; wrappers around `Channel.recv` alone are insufficient. A live capture is not possible from this placeholder.

## Required next tests, NOT executed

Disabled package: nonzero exit with no args and arbitrary args; static no capabilities/imports/network; zero syscalls that can dial; no dependency package selected. Small pure helper tests: exact 72-byte low/high body, wrong order, third range, duplicated locator/short hash, all 0..255 tags, budget at cap/remainder/overflow, backward clock/deadline. Future transport: absent/replayed/wrong-endpoint user authorization; denied DNS/second socket/alternate addresses; meter inbound+outbound control frames, partial writes, oversized prefix before allocation, budget exact and one over, wrong route/chunk order/duplicate level and header, stale point; only one optional address reply and bounded nonce echoes; full/partial proof distinct; actual source wire fixture replay. No public connection, live sender, original verifier result or any import in this package. No positive current authority.

The companion prior plan `future-tn10-readonly-capture-plan-01/package` is the full exact decision/scope/ordering and original source pins, with its independently read-only source checker receipt. Its actual network and original proof-validation gates remain unrun; this scaffold introduces no new gate or approval.

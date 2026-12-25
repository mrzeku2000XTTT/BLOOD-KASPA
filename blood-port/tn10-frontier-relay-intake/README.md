# Current TN10 frontier relay intake and independent expanded-source rebind

Blood 0.0.22, pinned Rusty Kaspa v2.3.0
`2607c4629fe3eddad4e957247c6955358fc96e04`. New **offline** integration
of actual verified frontier plan, canonical relay responses, actual
non-skip candidate proof and immutable expanded-source reveal. No
network request emission, peer admission, IBD body-fetch approval,
status promotion, transaction validation, UTXO application or live sync.

## Interface

`kaspa.tn10_relay_intake.start(bundle: kaspa.tn10_bundle.VerifiedBundle,
input: Vec<kaspa.tn10_bundle.Input>, visible_rows: [u64], batch_size:
u64, first_route: u32) -> Result<Session,Error>`.

Requires actual opaque non-skip fixed-proof verified source and the
exact original canonical input from which it was constructed. Invokes
existing `tn10-frontier-scheduler.prepare`, reveal and make_plan
(the real bounded history adapter, not caller-asserted ready flags).
Scenario replay clock is retained from actual bundle. Register only
the actual opaque Plan's **external missing direct parent** dry-run
relay batches; verify again that decoded unchanged canonical envelope,
route, nested typed RequestRelayBlocks (field10) and list are exact,
deduplicated and transmission_allowed=false. Local-reveal/higher-only
and declared-pruning intents are not registered as network relay
requests. Session private, no arbitrary public route, ID or status
injection. Request order within each route remains exact; different
routes may be received independently.

`receive(mut session, wire: [u8]) -> Result<Receipt,Error>`.

- Pinned relay handler consumes RequestRelayBlocks and replies with
  BlockMessage (outer field2), response_id equal to request route;
  request_id=0. Reject malformed outer envelope, unsolicited/unknown
  route, nonzero request_id, wrong response type (including
  BlockHeaders field41 or IBD BlockMessage field13), closed/reused
  route and out-of-order same-route candidate. This intentionally
  does not invent a relay-header-only reply path or let a separate
  header stream satisfy a block request.
- Decode actual BlockMessage via prior verified peerblockbody parser,
  including canonical HeaderWitness, actual decoded transaction list,
  computed transaction full-hash Merkle root linked to header.
  Require exact next expected canonical hash; wrong genuine alternate
  ID or incorrect body root cannot satisfy a request. Hash/root
  binding is structural evidence, not verified body consensus.
- Validate actual current TN10 header metadata (version, ≤16 direct
  parents, no origin, scenario clock, post-Crescendo DAA scope,
  max251 levels, compact bounds), and real **unchanged nonce** PoW
  against declared target. Reuse existing fixed-proof backend,
  exact pre-PoW and PoW digest/level. Reject unavailable or failed
  proof. No skip-PoW, candidate search or nonce modification.
- Only after all those checks stage a receipt: exact route/hash and
  canonical header preimage, root/transaction count, response SHA-256,
  measured pre-PoW/PoW/level. Stage marks that specific next pending
  entry Staged (replay cannot clear another request). Other IDs,
  current scheduler plan and visible set remain unchanged on failure
  and also remain unchanged after successful staging, until rebind.
  Receipt passes_declared_target=true, body_root_matched=true, but
  historical_context_authenticated=false, revealed_in_scheduler=false,
  live_admission_allowed=false. This never constitutes historical
  status authentication, expected DAA target, complete parent
  history, body isolation/authorization or admission.

`apply_expansion(mut session, expanded_bundle: VerifiedBundle,
expanded_input: Vec<Input>, independent_expected_pin: [u8],
next_first_route: u32) -> Result<Expansion,Error>`.

A received canonical header proof alone does **not** authorize
insertion. Require an independently obtained, authenticated expected
new source commitment AND the actual prior module's opaque verified
expanded bundle matching it. Unkeyed source digest is not an issuer
signature; the expected pin must be trusted independently. This
interface neither obtains that authority nor elevates peer claims
into it. Actual fixture expanded pins are produced by independent
canonical serialization of original committed public source rows.

- New source must contain **exactly** all old immutable headers in
  their old relative order plus all staged requested response headers
  byte-for-byte. No extra unrequested rows, omission, replacement,
  duplicate, incompatible proof witness, wrong clock or mismatched
  new count/pin. Existing verified expanded bundle must report the
  exact same candidate proof hash/pre-PoW/PoW/level and still
  explicitly wait for history (no live admission).
- Prepare new Scheduler through actual existing canonical/state window
  adapter, preserving previously visible old row IDs and revealing only
  genuine staged requested headers. New plan's actual missing
  dependencies rederived. Successful Expansion contains old/new source
  pins, exact added IDs in staging order, prior/new row counts,
  retired outstanding entry count, exact staged receipts with
  revealed_in_scheduler=true, renewed opaque Plan, all context and
  live-admission flags still false.
- Retire all previous route entries (including unresolved outstanding)
  only after complete successful state update. New route start must
  be strictly beyond session high-water route, never zero/reused.
  Late/old routes cannot be replayed after expansion; a fresh response
  on the renewed plan still must satisfy all verification. Failure
  leaves staged/current-plan state intact. No unknown externally
  requested header is simply marked present, even after measured
  proof. To process further expansions, acquire legitimate independently
  pinned expanded input again. Intake does not recompute earlier
  proofs: integrated caller separately opens the verified expanded
  bundle with the existing proof module before submitting it.

Read-only copies: `plan`, `outstanding`, `staged`,
`route_high_water`. All issuance in this module is an **offline**
dry-run plan, with no body-fetch gate or send function.

## Actual public same-block evidence, not generated peer traffic

Use the original immutable public current TN10 same-block
header+transaction capture in
`cli-replay/public-tn10-same-block/source.json` and
`vectors.json`, raw source batch hash
`e04a16f1c021b0aea8b1fb1935755080934c8472da41fb7ec081b44e089b364e`,
identical to original 251-header frontier capture. Independently
revalidate complete canonical header identity, full transaction
preimages/digests and exact actual Merkle roots via the preexisting
independent same-block oracle. Independently **reconstruct** byte-exact
pinned protobuf relay field2 envelopes via protoc from those actual
public records. No fabricated missing body, no claiming reconstructed
responses were received from a peer. Actual source URL recorded in
source receipt; no new external lookup/connection.

The network agent's isolated official Rusty Kaspa reference is
genesis-only and cannot serve these normal historical non-genesis
missing IDs. A real previously captured isolated reference genesis IBD
field13 envelope is included as an actual incompatible-response-type
negative; only reconstructed field2 public historical replies are
used for these frontier success tests. No external peer requests;
no need to run shared isolated genesis reference again to fabricate
non-genesis traffic.

| Actual requested original row | Exact body tx count | Relay envelope bytes | Actual measured proof level |
|---|---:|---:|---:|
| 7, d0f1fce1… | 1 | 2,059 | 21 |
| 6, f761b024… | 1 | 2,139 | 16 |
| 1, 8573dfbc… | 14 | 9,543 | 17 |
| 0, 8fd74661… | 7 | 7,962 | 17 |

Four distinct genuine public block replies, 23 root-linked transaction
occurrences, all exact fixed-nonce PoW evidence matches the earlier
independently measured actual header bundle oracle. No claimed
transaction consensus or accepted output state.

**Actual scenario A:**
- Start original row8 (7c5de0d4…) alone, prefix-independent pin
  `89849b161647e0952ae9cd5c5b9844a96ccedfa3fb69e25539069a3cb5eafb5a`.
  Its one requested missing direct parent is actual row7 route400.
  Exact genuine row7 response passes and stages, but row8 remains
  direct-parent waiting until independent expanded source rebind.
- Independently committed actual pair [7,8], pin
  `8806138f9b4bc2f5c8cfe82a77eac694321dd22f49de682ce3a54c651b53d1af`,
  separately real-PoW verified through prior bundle; exactly row7
  added/revealed, original row8 retained. Original route400 retired.
  Row8 direct-ready1 but ancestry-ready0 and live-ready0. The
  renewed real plan asks actual row6 via fresh route401. Old route400
  response rejected. Actual row6 response passes and stages again,
  but remains unrevealed without another independently committed
  expansion. No fabricated historical records.

**Actual scenario B:**
- Start original row2 (c994f12f…) alone, pin
  `2e7bfa4b5392acb8059eb585fb24678f3121f92b82a2cc2193a886a030d4671e`.
  Two direct missing actual parents on route600 sorted row1 then
  row0, both exact actual public bodies. Deliver row0 first and
  reject OutOfOrder; deliver row1 (14 txs) successfully; row1 replay
  does not satisfy row0. Then deliver row0 (7 txs), exact proof
  passes, both staged. Closed route repeats rejected.
- Independently committed [0,1,2], pin
  `1c188f7484047acd64e2e3b3e2074c53f0af0393dfbd4208457480cd2845bc73`,
  separately verified actual opaque bundle; exactly staged two
  revealed, original row2 retained, all old routes retired. Four
  genuine missing external direct parents still, renewed routes601/602.
  Direct-ready1, ancestry-ready0, IBD-body-ready0, live-admission0.

Negative controls: malformed envelope, wrong response route, wrong
request_id, unsolicited route0, actual header-only field41 chunk,
actual prior isolated genesis field13 reply, wrong genuine block ID,
wrong genuine body root, response replay, closed and retired route,
out-of-order same-route reply, invalid/missing expansion pin, changed
canonical expanded source, wrong count, reused route, no-staged
expansion. In a **private test-only outstanding-ID perturbation**,
fixed timestamp+1 with original nonce and genuine unchanged body
produces a canonically new ID and independently measured **invalid**
PoW. Exact matching private synthetic expected ID still fails real
PoW before staging, no public way to fabricate that outstanding
slot. This synthetic negative is not an actual network request or
new accepted proof.

## Reproduction

```sh
python3 generate.py --check
python3 run_tests.py /path/to/blood vm
python3 run_tests.py /path/to/blood native
```

Requires Python, protoc (or vtkprotoc-pv5.13), libnettle and verified
Blood0.0.22. Private verified Clang19.1.7 x86-64 native stage.
**3/3 VM, 5/5 native**, check/lint zero, no failures/skips/refusals.
VM actual one-request stage and real proof/root/route negatives.
Native additionally independently committed actual pair expansion,
renewed next response and actual ordered two-body expansion.
Previous modules imported unchanged; source-only runner uses the same
verified prior staging dependency graph and byte-identical existing
protobuf envelope codec. Independent fixture --check compares exact
source body/header projection, prior proof oracle, canonical body
oracle, pinned proto/flow source hashes, actual reference capture and
every wire size/SHA. See source-receipt.json.

Bounds: ≤512 pool rows, ≤4,096 outstanding IDs, existing prior
frontier batch1..64 and u32 route high-water checks, ≤2,114,560 byte
relay envelope, incoming canonical header ≤16KiB, prior verified
body/transaction parser bounds. No stream/network send or peer
connection, no historical state authority/issuer verification, no
complete DAA or PMT window, no current processing pruning point,
status adoption, higher-level proof validation, true body consensus,
UTXO/script/transaction acceptance or live chain operation. No mining,
signing, funds or publication.

Pinned upstream:
[relay request handler](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/v10/blockrelay/handle_requests.rs),
[request_block exact identity](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/v10/blockrelay/flow.rs),
[outer message fields](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/p2p/proto/messages.proto),
[header, body and relay request schemas](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/p2p/proto/p2p.proto).

# TN10 verified-bundle frontier scheduler (offline request planning)

Blood 0.0.22; Rusty Kaspa v2.3.0
`2607c4629fe3eddad4e957247c6955358fc96e04`. New standalone planner
composing the genuine 251-header current TN10 capture, the actual
existing `tn10-header-bundle-context` (non-skip proof) and
`tn10-window-history-bootstrap` conditional history receipts, plus
the pinned `peer-sync-messages` and `peer-message-stream` codecs.
**No transport sends, no historical authority promotion, no IBD body
fetch, no live admission or node sync.**

## Interface and trust

`kaspa.tn10_frontier.prepare(bundle: kaspa.tn10_bundle.VerifiedBundle,
input: Vec<kaspa.tn10_bundle.Input>) -> Result<Scheduler,Error>`
uses the prior opaque bundle of genuinely canonical non-skip PoW-checked
headers and exact KBTN1001 source commitment. Require exact ordered
input preimage/ID pin, row count and actual existing
`kaspa.tn10_window_history.from_verified_bundle`. The latter consumes
that same verified bundle and derives/cross-checks actual bounded
conditional suffix evidence; no proofs rerun by this planner.
The source commitment itself must already come from independently
authenticated source data, not a candidate-attested digest. No caller
record-list, proof-passed flag or authority-ready boolean can open
the private Scheduler. It holds only source-derived reference rows,
actual window receipt and explicit offline visibility state. Parse
canonical header references again for index construction only.

- Every row starts hidden in the local **already verified pool**.
  `reveal(mut scheduler,id)` and
  `reveal_rows(mut scheduler,rows)` are idempotent simulated
  receipt/reveal operations. They accept only IDs or indices already
  included in that immutable fixed-proof-checked bundle; arbitrary
  external missing ID receipt is rejected. Bulk reveal validates all
  indices before any mutation; duplicate reveals count once. This is
  not a peer response handler or verification bypass. An actual new
  header requires independently committed expanded input and its own
  genuine verification before preparing a new pool. No fabricated parent
  record or empty history substitution.
- `make_plan(scheduler,batch_size,first_request_id)` deterministically
  computes a read-only Plan. `requests`, `relative_order`,
  `row_waits`, `dry_run_batches`, `summary`, `plan_pin` expose
  copies; no mutation can turn a Plan into an authority.
- Aggregate every **explicit** missing direct/higher parent and actual
  declared pruning reference by canonical raw hash. Keep distinct
  occurrence counts, unique affected source rows and earliest affected
  row. Known verified but not revealed hashes are local-reveal intents,
  not external requests. External history remains unverified. Prioritize
  direct parent first, higher-only next, declared-pruning-only last;
  then earliest affected row and lexical raw hash. An ID with both
  direct and higher references remains just one direct request with
  both counts. Do not fabricate a missing implicit genesis fallback.
  Declared pruning-reference intent is not the authenticated current
  processing pruning point.
- Kahn relative topological queue of the **revealed verified** vertices,
  selecting lowest lexical raw hash among current observed zero-indegree
  vertices. Every present direct parent comes before its visible child;
  unknown parent is not silently marked processed. Propagate each
  immediate missing direct parent through visible descendants using
  exact set union/dedup (canonical raw-hash order); preserve separate
  missing higher parent set and declared pruning-reference visibility.
  Relative topology is not execution/admission order over a complete
  graph. A row with visible direct parents can still wait for missing
  transitive ancestry, higher refs and authenticated state/window gates.
- `RowWait.wait`: DirectReferences, AncestorFrontier, HigherReferences,
  AuthenticatedHistory. Every row explicitly carries true
  proof_verified_in_bundle, but predecessor_status_authenticated,
  processing_pruning_authenticated, historical_clock_verified,
  daa_window_authenticated, pmt_window_authenticated,
  ibd_body_fetch_allowed and live_admission_allowed are all false.
  No fake ready-header/IBD gate is supplied to the existing body
  delivery driver. Summary counts complete-context, body-ready and
  live-ready are hard zero. A visible verified unknown-pruning frontier
  is still blocked.
- Only when the entire verified pool is revealed, include the actual
  prior window adapter's conditional anchor, link length and DAA
  capacity/minimum/PMT deficits. Partial visibility hides full-pool
  hints (anchor sentinel row_count, links0, deficits661/150/27 and
  full_pool_window_hint_available=false); no absent cache is accepted
  as complete. Even the fully visible conditional diagnostics cannot
  authenticate historical windows, predecessor status or pruning.

## Canonical offline wire plans

Only **truly external missing direct parents** produce dry-run relay
request artifacts. Local-reveal intents are not sent; higher-only and
declared-pruning-only requests need appropriate genuine history/IBD
authority, not mislabeled relay body calls. Reuse actual typed
`kaspa.peersync.SyncPayload.RequestRelayBlocks`,
`payload_field` (10), `encode_payload` and exact
`kaspa.peerstream.encode_envelope`. Explicit nonzero request route
ID, response ID zero, 64KiB envelope bound. Batch size1..64,
monotonic consecutive checked u32 routes; route overflow rejected
without state change. Every `DryRunBatch` has transmission_allowed=false.
The existing network and IBD send paths are not invoked. A raw relay
request artifact does not prove a peer has the header, satisfy IBD
processing, or authenticate responses.

## Actual independent verification

Source pool is the prior public header-only projection:
`tn10-header-bundle-context/public-header-bundle.json.gz`, original
expanded batch SHA-256
`e04a16f1c021b0aea8b1fb1935755080934c8472da41fb7ec081b44e089b364e`,
KBTN1001 pin
`f6ece4c1bf1b9c121d7390515d771ac7d1215948fc8cb8f5697f0d5f1d60cfa1`.
Exact first five match the previously pinned public TN10 getBlocks
capture; expanded endpoint/time not independently established
(no new network request). Prior genuine 251/251 proof results validate
declared targets, not missing historical target computations. This
planner opens actual bundle once per integration lane and reuses the
same opaque verified pool across delivery states; no repeated PoW
inside scheduling or history bootstrap.

Independent Python oracle re-reads raw canonical public header
projection, verifies keyed BlockHash and exact prior commitment,
derives hash multiset counts and earliest dependent rows, computes
heap-based lexical Kahn order plus transitive missing-frontier
sets, and independently serializes protobuf nested payload and
outer route envelope. It uses the prior independent window receipt's
already established exact conditional suffix deficits, never Blood
scheduler results. Compare a digest of every request field, all
ordered queue/row-wait fields, every gate and exact wire payload/envelope
against actual Blood output. Seven explicit scheduling scenarios.

| Full visible actual pool | Exact result |
|---|---:|
| Fixed-PoW-verified header rows | 251 |
| Unique missing direct parent hashes | 5 |
| Unique additional higher-only hashes | 36 |
| Unique declared-pruning-only reference | 1 |
| Total deduplicated requests | **42** |
| Missing direct reference occurrences | 8 |
| Missing higher reference occurrences | 14,726 |
| Declared pruning reference occurrences | 251 |
| Immediate direct parents visible | 247 |
| Fully visible observed direct ancestry | **0** |
| Fully authenticated context / IBD body / live admission | **0 / 0 / 0** |

Four visible rows wait on immediate missing direct references; all
other247 wait on transitive ancestor frontier. Three canonical dry-run
relay envelopes for the five external direct hashes at batch size2:
route305419896/305419897/305419898, nested payload72/72/36 bytes,
envelopes81/81/45 bytes. No separate higher-only or pruning-reference
body request. Actual complete relative topo order begins
[3,1,0,5,2,4,9,10,6,7,8,11,12,13,14] and ends
[236,235,237,238,240,242,241,243,245,244,247,246,248,249,250].
Exact full plan digest
`77ca47492873b37311ba0ccf546432a7b97b196588f4fef9a291e72a22e1371d`
independent of source reveal order.

Specific actual partial scenarios:
- Two actual proof-checked headers, original source row1→row5, begin
  with empty revealed pool. Child alone produces one local-reveal
  intent for its verified-but-hidden parent, 33 additional higher
  external refs and one declared-pruning reference, no external
  direct relay request. Reveal true parent: one local intent resolves,
  three external direct requests arise; child now direct-ready but
  three transitive frontier hashes block it. Actual proof remains real,
  no external history or body admission.
- Full-source actual row250 alone: 37 distinct requests, four
  verified-but-hidden source IDs, no external direct relay. Reveal
  its original row249 parent: immediate direct-ready count1,
  transitive ancestry still zero ready. No hidden window hint.
- Seven noncontiguous actual rows yield 56 dedup requests,17 local
  reveal intents and3 external direct hashes; no admission.
- Reverse reveal of all remaining251 rows and alternate chronological
  reveal from independent state copies produce byte-identical exact
  full plan, including all wire bytes and queue order.
- Full actual row250 suffix displays conditional anchor11/163 links,
  DAA capacity deficit655, minimum deficit144, PMT capacity deficit25.
  Never convert suffix observations into a complete historical window.
- Negative controls: changed exact header preimage fails existing
  commitment; invalid bulk row list leaves visibility unchanged;
  repeat reveal idempotent; external missing ID cannot be revealed as
  verified; zero/over-limit batch, zero route and u32 route exhaustion
  refused without state mutation. All gates tested false.

## Reproduction, imports and limits

```sh
python3 generate.py --check
python3 run_tests.py /path/to/blood vm
python3 run_tests.py /path/to/blood native
```

**1/1 VM and 2/2 native integration declarations**, check/lint zero,
no failures/skips/refusals in explicit lanes. VM genuine two-header
proof pool with3 visibility states and negative controls. Native
additionally full251 pool with four visibility scenarios and alternate
reveal ordering. Large case deliberately native-only; no monolithic
VM scale claim. Official Blood0.0.22 and verified private Clang19.1.7
x86-64, offline.

Runner source-stages existing verified packages and actual window
history API imports, deduplicates byte-identical namespaces in the
temporary workspace, and stages the **unchanged canonical** envelope
codec from peer-message-stream under the real
`kaspa_peer_message_stream` package name with just its grpc-record
dependency for this test. No network/socket implementation is included
or called. Downstream can import the full actual existing stream
package instead. Source-receipt records previous proof, window and
projection hashes; exact schedule expectations and all source package
hashes. No earlier module edits.

Bounds: verified nonempty pool≤512 headers, ≤4096 total reference IDs,
underlying canonical proof package's 16KiB per header/2MiB total
bound; no unseen predecessor resolution. Bounded visibility input≤512,
external request batch1..64, no zero/origin hash request,
u32 route ceiling, fixed 64KiB outer payload limit. No live network,
actual peer receipt, authenticated history restoration, pruning proof
adoption, mature status database, UTXO or body fetch, transaction
verification or admission. No mining, signing, keys, funds or publishing.

Primary pinned source references:
[peers protocol messages.proto](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/p2p/proto/messages.proto),
[header parent relations](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs),
[pruning and DAA admission](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/header_processor/pre_pow_validation.rs),
[sampled historical windows](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs).

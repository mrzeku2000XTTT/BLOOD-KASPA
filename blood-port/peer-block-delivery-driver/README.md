# Blood peer block delivery driver (bounded offline integration)

This is a Blood-native transport-to-validation integration built on the
previous actual reference checkpoint and real bounded block-admission queue.
It consumes actual captured genesis bytes; the historical descendant
messages are independent protobuf reconstructions from complete public
archive data, **not captured network traffic**. Neither a live IBD session
nor full consensus block admission is implemented here.

## Trust boundary

`bootstrap(capture)` runs the existing checkpoint's four-response native
verification (locator 54, DoneHeaders 43, IbdBlock 13 route 23, BlockBody 57
route 24), already captured from the checksum-verified official Rusty
Kaspa v2.3.0 on an isolated loopback fresh TN10 reference. It rederives the
sealed TN10 genesis witness and exact image using the prior modules. Only
that pinned genesis creates an externally known queue Body witness.

`checkpoint_image` returns an unchanged replayable genesis-only KBSYNC01
image. `summary` exposes the actual authenticated genesis hash, verified
empty MuHash root and zero UTXO count, virtual genesis sequence seed,
local row count and body-link count. Its `trusted_checkpoint` always remains
genesis. No supplied later header, body, candidate hash, peer status,
operator assertion or successful local subset check promotes trust.
The driver's genesis seed and queue are private and it exposes no
arbitrary trusted-status injection. The image is a portable genesis
checkpoint, not persistence of post-genesis queue state.

## Driver behavior

- `offer_header(wire, expected)` accepts an ordinary field-41
  BlockHeaders envelope (one header, both route IDs zero). Uses actual
  pinned transport decoder and canonical BlockHash. The caller's candidate
  expected hash binds identity but is not authority. Genesis resubmission,
  other modes/routes, malformed/oversized inputs, identity mismatch and
  multi-header chunks are refused. The exact duplicate is idempotent.
  The real validation queue receives the immutable canonical header.
- `begin_delivery(id, Body|Full)` allocates a fresh, nonzero bounded
  request route: field 58 RequestBlockBodies or field 26 RequestIBDBlocks.
  `pending_request` returns the exact pending bytes. Only one pending
  request, for an already queued and not-yet-delivered header; cancelling
  or completing a route never reuses it. These bytes are for **offline
  replay only**, even when a header lacks all context. This is *not* a
  permission to do actual IBD body fetch; the existing IBD session
  explicitly requires completed consensus header prerequisites before
  that live-flow stage.
- `receive(wire)` accepts the matching response field 57 or full block
  field 13, exact nonzero response route and request ID zero. Full block
  decode independently binds the header and body; its canonical header
  and recomputed block identity also must match the queued candidate.
  Split body decode must match the queued header's actual Merkle root.
  Each ordered transaction is sent as canonical preimage to the actual
  block-body validation queue. Wrong route, bad encoding, wrong root,
  wrong full-block identity or queue refusal leaves the outstanding
  request available for retry. No duplicate response is treated as a
  new delivery, and no body can silently replace a bound candidate.
- `review(id, observed_ms)` invokes the real queue's actual isolation
  and bounded contextual/header/body pipeline. The sole supplied complete
  inherited anchor is sealed configured genesis (empty inherited window
  caches, no predecessors). No non-genesis prior context is invented.
  Actual PoW checks, body-rule outcomes, local dependencies/phase and
  ready list are surfaced via `status`, `ready` and `known`.
  Archived cases use explicit known header timestamp observation, not
  today's clock or network acceptance assertion. Missing header history
  yields a real failure to obtain context, not a fake success.

Local bounds: 8 queued headers, 128 KiB per supplied envelope, 16 unique
request routes from 400, one outstanding request. Underlying transport
expanded-header/transaction limits and real queue 64 KiB canonical-header,
128 transactions/body, 64 KiB/transaction, 1 MiB canonical-body,
16 MiB retention bounds remain active. The bounded decoder may allocate
larger intermediate expanded parent lists within its earlier limits.
The driver retains duplicate canonical header bytes for full response
matching, excluded from the queue's reported retained bytes. No eviction,
asynchronous processing, socket, real peer authorization, state mutation
beyond local in-memory evidence queue, mining, signing, broadcast or
publication.

## Actual public archive evidence

The three complete archived TN10 blocks and 22 exact canonical
transaction hashes/roots are independently validated by the existing
unmodified `cli-replay/smoke_same_block.py` public fixture oracle. The
generator also computes each canonical transaction using an independently
written serializer. It converts the unmodified archived expanded header
parent vectors to exact cumulative-level runs as pinned Rust conversion
does, and encodes every envelope via original v2.3.0 protobuf schema using
protoc 3.13.0. The actual captured genesis four responses are likewise
independently checked for byte identity to the pinned schema again.

The three archive candidates are 8fd746...3860 (7 transactions),
8573df...7b81 (14 transactions), c994f1...a24b (1 transaction).
The third candidate's actual direct parents are the first two archive
candidates. The sequential native test receives them all through the
driver, two split bodies plus one complete IbdBlock. All three actual
headers pass their real isolation/PoW gate, all bodies pass actual
body isolation, and all three remain WaitingHeaders with actual
ContextFailure/Unavailable/MissingParent. Even the third block's two
locally delivered preceding parents do not become trusted solely because
they were delivered. There is no proof of a continuous chain from
genesis, authenticated full past, DAA/PMT windows, pruning/acceptance
data, script/UTXO admission, or virtual advancement.

The separate nine explicitly synthetic fixed-nonce, zero-target
hash-linked headers test capacity and parent scheduling/absence; they
cannot produce a trusted witness. The first synthetic response carries
the public genesis transaction body for root binding evidence only.
The ordinary proof gate reports UnsupportedProof. No nonce search or
mined/valid synthetic blocks are claimed.

## Verification

- 10/10 pure VM, 13/13 native, check OK, zero lint findings.
- The 14-transaction full path exceeded Blood's default VM 64 MiB
  allocation cap. Three heavyweight multi-block/full cases therefore
  run in the native lane only; a 1-transaction full-block VM test
  independently exercises that path. The initial interpreter refusals
  were resource caps, not assertion failures.
- Positive tests include exactly the actual captured genesis checkpoint,
  both actual historical wire forms, public 7-transaction and 1-transaction
  split body and 1-transaction full VM cases, and a real header-only
  context block. Negative tests cover mutated genesis, wrong claimed
  hash, route mismatches, wrong body root, complete wrong full-block
  identity, unsought responses, duplicate delivery, cancelled-route
  replay, malformed/truncated/oversized wire, multi-header scope,
  capacity, missing pending parent, zero-target proof and unchanged
  trusted checkpoint.
- `SOURCE-SHA256.txt` contains 52 exact additional source fingerprints;
  the prior 46 source fingerprints and actual capture receipt are also
  checked by its generator. Eight duplicate header/tx/Merkle sources
  and the duplicate target helper are verified byte-identical before
  reuse. All production source bytes are staged unchanged. Temporary
  manifests adapt existing duplicated txcodec package name, omit
  test-only dependency declarations, relocate existing workspace-only
  toolchain fields, and select prior pure checkpoint logic without its
  unrelated host filesystem capability. No prior source is changed.
- `FIXTURES.json` contains actual public block IDs, roots, tx counts,
  exact message sizes/routes, capture/source digests, observation times
  and parents. `VERIFICATION.json` records measured lane scope.
  Build/test caches, executables and chain state excluded.

Reproduce offline with previously verified Blood 0.0.22 and native Clang 19:
```sh
export TMPDIR=/absolute/private/workspace-scratch
mkdir -p "$TMPDIR"
python3 verify_delivery.py --blood /verified/blood --native
```
The test harness only reads local public fixtures and pinned source. It
does not connect to any service.

## Pinned primary references

Rusty Kaspa v2.3.0, commit
[2607c4629fe3eddad4e957247c6955358fc96e04](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04):
- `protocol/p2p/proto/{messages,p2p}.proto`: actual envelope IDs,
  request/response and typed block messages.
- `protocol/p2p/src/convert/{header,tx}.rs`: exact parent-run and
  transaction wire conversion.
- `consensus/src/pipeline/{deps_manager.rs,header_processor,body_processor}`:
  block scheduling and isolation vs contextual progression. Existing
  queue's README specifies its bounded simulation and remaining gaps.

The existing actual reference capture proof is in
`../peer-sync-checkpoint/fixtures/genesis-capture.json`, tied to the
prior isolated mixed-reference execution. Archived historical source
and exact canonical vectors are in
`../cli-replay/public-tn10-same-block`; no additional downloaded files
are required.

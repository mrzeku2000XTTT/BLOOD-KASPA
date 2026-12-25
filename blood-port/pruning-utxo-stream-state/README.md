# Pruning-point UTXO stream state (offline Blood)

Actual nested pruning-UTXO codec and staged verified importer, with an
explicit protocol receive state machine, a narrow previous IBD handoff,
and checked message-stream integration. No live peer connection, proof
authentication, full IBD, real DB/node activation, wallet keys or funds.

## Pinned protocol anchors

Rusty Kaspa v2.3.0 checkout:

- protocol/p2p/proto/p2p.proto and messages.proto:
  RequestPruningPointUTXOSetMessage (outer field **44**, nested pruningPointHash),
  PruningPointUtxoSetChunkMessage (**25**, repeated outpoint/UTXO pairs),
  RequestNextPruningPointUtxoSetChunkMessage (**33**, empty),
  DonePruningPointUtxoSetChunksMessage (**34**, empty),
  UnexpectedPruningPointMessage (**27**, empty).
- protocol/p2p/src/common.rs: DEFAULT_TIMEOUT = 120 seconds;
  make_message! sets both route IDs blank. Pruning UTXO request, response
  and continuations use blank routing, unlike ordinary body fetch.
- protocol/flows/src/ibd/streams.rs, PruningPointUtxosetChunkStream::next:
  increments count after each decoded chunk and requests next window on
  multiples of IBD_BATCH_SIZE (**99**), even if the 99th chunk is empty/final.
  Explicit Done terminates, UnexpectedPruningPoint, connection closed,
  wrong message or timeout fails.
- protocol/flows/src/v10/request_pruning_point_utxo_set.rs:
  verifies requested pruning identity each read; retrieves up to
  1000 UTXOs/chunk, waits for continuation every 99 messages before
  checking whether the short chunk is final, then sends Done.
- protocol/flows/src/ibd/flow.rs: actual no-shared/proof branch requires
  validated headers proof, trusted blocks, then SMT import before pruning
  UTXO synchronization. sync_pruning_point_utxoset combines chunks and
  invokes real consensus import. Its caller's later consensus activation
  and stability marking are **not** represented by this local package.

Actual prior Blood dependencies: peer-ibd-session ordinary locator
session, peer-message-stream typed incremental outer protobuf/gRPC record
decoder, pruning-utxo-import actual nested codec and staged UTXO/MuHash
check/atomic artifact, and utxo-state. Dependencies staged unchanged in one
declared workspace; the byte-identical peer-body/header family from the
IBD workspace is reused, avoiding duplicate namespaces.

## Exact supported state/order

start_from_ibd accepts actual prior ordinary IBD Session only in
**NoShared** (v10/v11), with locator-advertised pruning identity exactly
equal to independently supplied pinned header hash and current local
pruning point. External caller attestations must assert proof validated,
trusted blocks ready and SMT ready; pin must declare independent
external authentication. NoShared alone does not authorize pruning-state
sync. Actual prior importer checks the supplied pin's canonical header
identity and root; the declaration is **not** cryptographic proof.
Known/public header alone is insufficient. This narrow bridge does not
implement catch-up or stale point changes, and does not mutate ordinary
IBD into synced/complete.

Start emits exact blank-route field 44 and enters Receiving, representing
request issued in the offline transcript, not a network send. receive
accepts actual prior typed Envelope; receive_wire decodes a full outer
envelope using actual prior decoder; receive_event accepts Routed events
from actual incremental gRPC decoder. External caller manages dedicated
peer/connection routing (blank IDs cannot identify a unique peer).
Each call checks independently tracked current pruning point stays
identical to pin; nested chunks have no point/ordinal fields.

Receiving chunk 25:
- Actual prior decoder, raw byte/count bounds, actual previous immutable
  state validation per wire chunk. Duplicates within/across chunks refuse
  immediately, including while a group is buffering.
- Groups of up to **4** decoded wire chunks are re-encoded and appended
  in actual prior staged importer. This keeps existing 64-local-chunk
  cap while supporting 256 wire messages and true 99-message boundaries
  on artificial small partitions; still only 256 imported rows. Grouping
  does not change wire message count, order or commitment.
- Every 99th wire message transitions to WindowPaused. No further chunk
  OR Done accepted until explicit request_next emits one exact field
  33 empty blank-route continuation. Then Receiving. A trailing empty
  chunk counts toward the window and disallows any further chunks.

Done 34 explicitly empty, in Receiving after at least one chunk, flushes
remaining actual importer group; prior finish checks pin/count/root
and authenticating declaration. Independently matches complete logical
witness against all decoded wire rows. Returns **CompleteEvidence**, not
node sync or consensus activation. Root/artifact accessors are read-only
and only available after this state; native publish requires current
local pruning point equality and uses actual prior atomic create-only
import artifact.

UnexpectedPruningPoint, malformed envelope/control, wrong route/pin/
phase, duplicate/oversized chunk, root mismatch, timestamp rollback/
timeout, or EOF before Done terminally poison session and discard stage
and unpublished evidence. Explicit invalidate clears even completed
evidence. Clean record boundary alone never equals Done; EOF after
expected Done preserves evidence, not node readiness. Deadline equality
fails closed; deterministic monotone caller clock re-armed at each
chunk and continuation. No actual async queue/socket backpressure.

## Verification

Use a dedicated workspace TMPDIR, then:

    python generate_fixtures.py
    python run_tests.py /path/to/blood vm
    # Configure verified LLVM 19 staged toolchain / BLOOD_CC if necessary.
    python run_tests.py /path/to/blood native

Independent libprotoc 3.13.0 against original p2p.proto/messages.proto,
previous independent artificial fixture artifact, and independent
Python standard-library BLAKE2b, ChaCha20 rounds and exact integer MuHash
for artificial 98/100-row header claims. 24 exact outer/header/input
fixture vectors and 100 independently protoc-encoded one-row chunks.
Public pinned TN10 genesis header only tests refusal without independently
authenticated proof. No live data, private keys or network activity.

The actual sender normally produces full 1000-row chunks until last.
The smaller synthetic partitions exercise receiver's exact 99-message
pacing despite lab row cap; they do not establish full-size live IBD
or a real valid chain.

Tests cover actual prior NoShared v10/v11 locator handoff, exact initial
and continuation bytes/routes, fragmented prior gRPC record decode,
correct multi-chunk artifact, incomplete/clean EOF, timeout and
rollback, proof/SMT/wrong-point gating, wrong route and UnexpectedPruningPoint,
wrong message direction, duplicate/missing chunks, malformed controls,
root mismatch, final empty and exact window pause, continuation at the
99th including final empty, 100th only after request, premature Done/
timeout, exact native durable readback/idempotence only after verified Done.
Native actual 98-/100-row window root equals independent Python root.
Four full 99-wire-message tests exhausted the default 64 MiB VM allocation
budget; explicitly run them natively, while VM tests smaller actual
importer transcripts and the same production continuation predicate.
No cap raised.
Final verification: **12/12 selected pure VM, 17/17 native tests passed; check and lint clean.**

## Remaining limitations

- At most 256 wire chunks/unique rows, 4 MiB aggregate wire, prior
  2 MiB/chunk, 4 MiB artifact, 64 coalesced local chunks, 1 MiB physical
  snapshot; not real pruning set scale. No partial resume; failure
  demands fresh independently authorized session.
- Caller must independently authenticate actual pruning proof/headers,
  peer identity/source, trusted blocks and SMT and maintain current
  point and subscriptions. No real peer, full IBD, catch-up, actual
  network/DB migration, consensus contextual validity or stability flags.
  Prior importer's atomic artifact limitations apply; this package's
  own tests do not claim new disk crash-cut counts.

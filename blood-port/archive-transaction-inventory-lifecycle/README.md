# Original transaction inventory lifecycle (Blood-native bounded archive lab)

Distinct next step after the exact prior transaction request scheduler.
Implements inventory arrival FIFO/dedup, time-or-capacity drain and known
transaction filtering. No actual mempool admission, live transaction
broadcast, public peers, signing, keys, funds, real transfer, or new state
store. This is a private direct local h2c fixture exchange of original
public archive IDs and original signed body preimages only.

## Pinned original reference

* `protocol/flows/src/flowcontext/process_queue.rs` uses insertion-ordered
  deque plus set for duplicate elimination; dequeue removes membership.
  Blood's bounded pending vector preserves the same order and dedup.
* `protocol/flows/src/flowcontext/transactions.rs` adds arriving IDs, waits
  only if time since last completed spread is **less than 500 ms** and queue
  is **below** the inventory capacity, otherwise drains the entire queue in
  bounded chunks. Last time is set **after** all messages are sent, even for
  an eligible empty call. The lab's opaque flush plan and explicit
  `inv_complete` preserve that ordering, with checked completion timestamp
  supplied by the caller. Rust's official cap131072 is replaced by prior
  exact bounded wire codec **32 IDs**, total pending cap64. The upstream
  scanning-task, actual Hub fanout, throttle and rebroadcast task are
  distinct and not claimed here.
* `mining/src/mempool/mod.rs::unknown_transactions` filters existing
  transaction-pool and orphan-pool IDs, then accepted transactions;
  `mining/src/mempool/model/accepted_transactions.rs::unaccepted`
  retains input order. `filter_inv_fixture` implements precisely that
  membership predicate, with ready > orphan > accepted reason precedence.
  The supplied rosters are **fixture membership only** and cannot create
  actual pool, orphan, accepted or state authority.

## APIs and verified original data

Opaque `InvQueue`, `InvFlush`, `KnownInvFixture` in
`kaspa.mempool_validation`. `new_inv_queue`, `inv_arrival`,
`inv_flush_wires`, `inv_complete`, `inv_queue_report` preserve FIFO
uniqueness, pending/active isolation and stale completion refusal.
`new_known_inv_fixture` and `filter_inv_fixture` return explicit
unknown-order and category counts; report is deliberately non-authoritative.
The previous exact transaction request scheduler consumes the filtered
subset, so global in-flight/observed ownership and ordered actual original
response checks are retained. NotFound and accepted-context gates remain
separate. No scheduler receipt is a contextual admission or broadcast token.

`generate.py` independently rederives 31 additional genuine signed archive
transaction IDs, full witness hashes and canonical preimage checksums from
the pinned original public Custom450 archive, plus the three frozen A/C/B
original signed bodies. It intentionally emits **ID-only** extra inventory
fixture metadata, not their body bytes and not fabricated active
mempool membership. Independent protoc creates 32+2 inventory frames,
four-ID repeat and exact three-ID request from the original IDs. The
payload codec and native gRPC/handshake helpers are reused exactly.

## Actual native direct isolated-proof run

Two independent local native v11 processes (producer/requester) with actual
handshake and matching bilateral Ping/Pong. The producer **generates** wire
frames from local FIFO arrival/flush implementation, not fixed preencoded
inventory replies. Scripted logical times 100/200/300 ms first queue three
IDs, repeat one duplicate, then add 31 originals. This triggers early
capacity drain of 34 unique IDs as actual inv **32+2** even before 500 ms.
Requester filters 10 ready, 10 orphan, 11 accepted fixture memberships,
preserves order of the remaining three original A/C/B IDs, and sends only
one exact three-ID request through the existing request scheduler. Actual
original signed canonical bodies round-trip with exact ID/full witness hash
and are retained only as structural archival observations, not admitted.
The second frame is all known. Producer requeues four IDs at logical
799 ms (499 since completion) and repeats one at 800; exact 500-ms equality
flushes one repeat inventory. Requester filters one known fixture membership
then skips the three already observed bodies with the prior scheduler,
sending no repeat request. Seven actual application envelopes match
independent original protobuf bytes and exact sender/receiver logs.
No file written in the two native process environments.

**Timing distinction:** these logical fixture timestamps exercise the
actual native queue algorithm (including early capacity, exact equality
and completion timestamp), not a measurement of physical network interval
or real production spread timing. Pure VM/native tests additionally verify
delayed completion, eligible empty flush resetting the clock, FIFO
duplicate suppression, busy/stale/wrong clock/capacity controls and
overlapping known membership precedence. VM/native5/5 each (3 new pure
declarations + 2 prior exact codec tests), lint0, seven external compiler
privacy denials; no previous request scheduler/admission replay tests
rerun. Previous source packages unmodified.

## Reproduce

Pinned Blood 0.0.22 and verified compatible native LLVM19, Linux
user/PID/network namespace support, Python3, protoc, exact source tree
and materialized pinned public original archive corpus (same as prior
archive transaction relay fixture instructions). No real Kaspa node,
wallet, mempool, retained archive store or raw prior private capture needed.

```sh
BLOOD=/absolute/path/to/pinned/blood ./test.sh /new/private/scratch
```

The deterministic stage checks prior frozen scheduler/codec/transport
source manifests and reuses exact source helpers. The separate local port
is OS-assigned, literal 127.0.0.1, isolated namespace only `lo`, no outside
routes. `VERIFICATION.json` contains inspectable actual hashes, counts,
scope and timing labels. Private raw observed transcript is retained
locally with a digest, not published or reencoded. Actual bytes require
rerunning the same isolated native exchange. No binary included.

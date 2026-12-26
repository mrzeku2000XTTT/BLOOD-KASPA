# Bounded transaction inventory/request ownership (native local archive lab)

A distinct missing transaction relay scheduling lane, additive to the prior
exact `archive-transaction-relay-loopback` codec and contextual recipient
work. No new mempool or accepted-state authority. Uses only original
publicly archived signed fixture transaction preimages A/C/B (rows
4996/4995/5000 of pinned Custom450 historical source), native Blood on two
separate localhost peers and one requester. No private keys, signature
creation, real funds, current transaction admission, broadcasting, relay to
public peers, or new state/database files.

## Exact original reference and intentional bounded differences

Pinned Rusty Kaspa 2.3.0 source:

* `protocol/flows/src/v10/txrelay/flow.rs`: unknown-in-mempool filter and
  shared request-scope acquisition; request ID order; one Transaction or
  TransactionNotFound for each requested ID; compare actual returned ID;
  out-of-sync disables production relay. Production inserts and broadcasts
  validated transactions later; those functions are **outside** this lab.
* `protocol/flows/src/flow_context.rs`: global
  `shared_transaction_requests`, `RequestScope`, `try_adding_request_impl`,
  `REQUEST_SCOPE_WAIT_TIME = 1 second`, strict timestamp greater-than
  condition and reservation drop. The upstream implementation may reacquire an
  occupied entry after that time, and uses scope drop for removal. This
  Blood lab deliberately has local owned epoch tokens and explicit stream
  retirement: an old lease cannot retire a successor; no overlap is silently
  trusted. This is a bounded safe-lifetime refinement, not byte-for-byte
  reproduction of Rust's concurrent RAII/drop implementation.
* `protocol/flows/src/flowcontext/transactions.rs`: upstream
  `MAX_INV_PER_TX_INV_MSG=131072`. This lab uses the earlier exact **32 ID**
  codec cap, two private role connections and 64 transient observations,
  no production scaling claim. Throttling hysteresis/throughput policy and
  the separate 120-second upstream read timeout are not ported here; local
  fixture transport has its independent 30-second guard.
* `protocol/p2p/proto/{messages,p2p}.proto` and
  `protocol/p2p/src/convert/tx.rs`: InvTransactions field 15,
  RequestTransactions field 12, Transaction field 3 and NotFound field 21,
  both request/response route IDs zero in this original tx flow. Local
  lease epochs never appear on the wire. The prior Blood codec, exact
  structural transaction prepare and canonical ID/full-hash decoder are
  unchanged, and all archived bodies are encoded from existing canonical
  bytes rather than generated or signed anew.

## Native scheduler contract

Opaque `TxRequestSchedule` and `TxLease` in
`kaspa.mempool_validation`. One active ordered batch per peer, globally
deduped against independently supplied local-known and completed transient
observations. `tx_schedule_inventory` parses the exact prior bounded
canonical inventory and generates only the missing/unowned subset's exact
request. `tx_schedule_receive` requires matching source, exact live lease
epoch and next requested ID. Early finish, wrong-order reply, malformed,
extra, old/stale and wrong-peer replies refuse. Partial responses are held
only until batch finish; on abort/expiry they are discarded; NotFound never
becomes locally observed or a success authority. `tx_schedule_expire` requires
strictly greater than 1000 ms after reservation, explicit retirement before
fresh request and the caller's no-route stream close. Stale abort cannot
remove a successor's claim. Local logical time must be monotonic.
`tx_schedule_report` and batch receipts report only archived structural
observations; no replacement for contextual recipient verification, actual
mempool availability, current admission or broadcast. The caller's known
list is only a lab dedup input, never current acceptance evidence.

## Actual isolated process proof

Two real native gRPC h2c bidirectional streams use original protocol v10 and
v11 handshakes, independent role identities and matching Pings/Pongs. Peer A
advertises exact original A/B, peer B advertises A/B/C plus unknown. Requester
holds both disjoint requests simultaneously: A asks A/B; B asks C/unknown.
B returns exact original C and NotFound. Passing B's actual C reply to A's
lease refuses; B then completes its proper ordered batch.
The requester intentionally leaves A's actual reply queue undrained past
the measured >1-second local deadline (this is not a claim of packet loss
or spontaneous network delay), retires A, reads and rejects **both actual
late archived messages** under the retired lease and closes that stream.
B advertises A/B anew; a fresh epoch requests both. The old A abort cannot
retire B's successor. B returns the two original bodies in order, and
the native scheduler verifies the actual three canonical original IDs and
full witness hashes without contextual acceptance. Exactly 12 actual
application envelopes match an independently reconstructed original
protobuf-oracle transcript, official protoc round-trip and each server's
actual sent/received bytes. No files created in any peer/requester environment.
No public peer, admission, broadcast, new funds/signing, live current
compatibility, or claim of actual historical network relay.

VM/native 5/5 each (three new scheduling declarations + two prior unchanged
codec fixtures), zero lint findings, seven external compiler privacy
refusals (lease/schedule mutation/read, private lookup, plain report to
sealed scheduler, observation to mempool or candidate). Pure tests cover
abort-after-partial, NotFound eligibility, dedup, stale/wrong peer,
wrong-order, extra and malformed inventory, invalid peer, strict deadline
boundary, monotonic time and incomplete batch.

## Reproduce and scope of receipts

Use pinned Blood 0.0.22 and verified compatible native LLVM19, Linux
user/PID/network namespace support, Python3 and protoc, with the previous
exact workspace source. No actual prior current/archive node store needed.

```sh
BLOOD=/absolute/path/to/pinned/blood ./test.sh /new/private/scratch
```

The deterministic stage preserves the prior exact codec and pinned native
transport. Only the disposable app stage replaces previous test listener,
removes the old heavy archival replay test declarations and adds the new
scheduler and fixtures; no older package edited. New scheduler test does
not invoke the previous contextual admission or state writer. The original
public transaction fixture and protocol source hashes are independently
pinned. `VERIFICATION.json` is inspectable SHA/size/identity/result-only
evidence of the actual native test; the private raw observation log is
retained locally with its SHA, **not published or reencoded**. Its actual
bytes can be reverified by the isolated rerun, without requiring the raw
withheld log. No opaque capture/binary included.

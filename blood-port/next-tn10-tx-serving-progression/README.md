# TN10 transaction-serving response planner
Pinned official Rust v2.3.0 commit 2607c4629fe3eddad4e957247c6955358fc96e04.
Distinct from earlier client relay receiver/request lifecycle and peer
selection transcript review: this native Blood diagnostic constructs
actual protobuf responses from a raw incoming RequestTransactions
record without needing a preexisting complete response transcript.

Upstream RequestTransactionsFlow rejects ID counts above 131072 before
converting IDs, then queries TransactionsOnly for every ID in the incoming
order, including duplicates. Empty requests return no records. Ordinary
ready pool content yields Transaction; orphan/accepted/unknown without
ordinary ready yields TransactionNotFound. No server near-sync requirement
in this method. Previously compiled exact asynchronous Rust serving loop,
Mempool.get_transaction and TransactionQuery were rerun; seven original
results include duplicate order and overlapping ready/orphan sets. Actual
original extracted Rust cap guard compiled independently with typed
fixture message and returned exact expected values at 0,1,1024,1025,131071,
131072,131073.

## Typed, bounded and fail-closed
- Field12 route zero, canonical original nested protobuf IDs, order and
  repetitions preserved; exact cap validator accepts max 131072 and
  rejects cap+1. Separate local planning limits of 1024 request rows,
  16 earlier opaque receipt batches, 1024 witness rows, 2 MiB canonical
  content and 2 MiB total response bytes. Outer decode bounded to
  4,718,640 bytes so cap+1 is rejected precisely when canonical.
- Scope must be protocol 10/11 and nonzero reported incoming owner with
  exact generation/source/lifecycle; same sealed configured local genesis
  and earlier completed relay receipts with matching base, allowing
  distinct earlier reported peer owners. Every received witness must
  precede request observation. Missing ready content or conflicting full
  same-ID witness refuses. Reported pool entries individually unique but
  overlap across ready/orphan/accepted allowed, matching actual
  TransactionsOnly lookup preference.
- Canonical native field3 encoder implements pinned consensus->protowire
  TransactionMessage and nested input/outpoint/public key/subnetwork;
  omit scalar defaults, preserve required nested message presence,
  correct v0/v1 compute commitment and storage mass. Legacy no-covenant
  subset only; refuse covenant or unsupported content. Re-decode through
  existing witness parser and require exact ID, full hash and canonical
  preimage before constructing bounded route-zero envelope. Field21
  NotFound includes exact nested transaction id. Structural v1 coinbase
  wire may round-trip but known no-input content cannot be claimed ready.
- Raw request, generated response rows, timestamp, exact scope and local
  witness retained inside opaque Plan; entire reply plan is withheld if
  any bound, source, content or route validation fails. This is output
  preparation only, not a connection or live serving engine. Reported
  ready/orphan/accepted/unknown state does not authenticate actual
  positive or negative local lookup. Actual serve, pool status, absence,
  admission, broadcast and synced flags always false.

## Evidence
Earlier signed genuine archived v0 a,b and 88-input x, and structural
v1 coinbase c, canonical hashes independently rederived from original
archive parser. Original pinned protobuf schema independently generates
46 wire vectors and matches exact historical reconstructed field3/21
bytes. Additional actual protoc hashes for 1024/1025/131072/131073
repeated-ID request frames; native constructs exact framed bytes and
SHA checks those four cases. 300 actual x duplicates pass official
request count, but hypothetical output exceeds local 2 MiB aggregate;
native refuses before returning any plan. No newly acquired network
records or real pool/peer state.

8/8 final VM pure and 10/10 optimized native; check/lint zero;
one expected external opaque plan forgery denial. 108 staged source
pins. Reproduce vectors.py with restored BLOOD_RESTORED_PORT_ROOT, exact
v2.3.0 upstream and verified Rust 1.95.0 and protoc; --write generates,
omit --write verifies. stage.py stages exact earlier peer-selection
source in unique empty directory; Blood0.0.22 offline check/lint/test
txserving, VM -k pure, native --release, --timeout 180. Copy
forge-denial.blood.txt only temporarily for compiler expected denial.
No external peers, network writes, mining, wallet, or signer.

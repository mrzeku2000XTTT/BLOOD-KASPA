# TN10 source-bound transaction relay progression

Pinned Rusty Kaspa v2.3.0 commit 2607c4629fe3eddad4e957247c6955358fc96e04:
the transaction relay uses blank-route InvTransactions15,
RequestTransactions12, and exactly one ordered Transaction3 or
TransactionNotFound21 per requested ID, no terminal P2P message.
It first requires a nearly-synced consensus; then unknown_transactions
filters known ready/orphan/accepted mempool IDs, attempts shared
request-scope acquisition and applies reported TPS throttling. It
validates returned transaction IDs in exact request order, and only
after reading the whole batch performs consensus/mempool validation.
NotFound is a peer assertion, not authenticated transaction absence.

This Blood package provides a source-bound **structural diagnostic**,
not a live request path or mempool implementation. It requires the
actual previously verified opaque local genesis status authority and
binds it with nonzero owner, protocol10/11, generation/source/lifecycle,
raw inventory, observed request and response records and supplied
monotonic timestamps. Actual current near-sync/transaction status and
shared request scopes are unavailable: all filters (ready/orphan/
accepted/in-flight) and throttle/TPS/freshness are explicitly reported
diagnostic inputs, never authenticated premises. All authorization
flags stay false. A runtime must independently provide actual
transport owner, generation/state and current authenticated status
before any network requests are eligible.

Exact canonical nested list shape and full official 131072-ID count
parser tested at the exact cap, malformed inner tag and cap+1. The
diagnostic capture deliberately limits inventory/request count to 1024,
2MiB cumulative application bytes, per-read 120 seconds, 900-second
full capture horizon. This smaller capture cap is not a claim that
Rust rejects the larger official inventory. Duplicate announced IDs
are permitted then deduplicated by the reported request-scope model;
the actual upstream throttle loop's zero-limit first-candidate quirk
is retained. Exact request list/order, blank routes, expected response
IDs, canonical transaction full hash and versioned IDs from existing
Blood decoder; complete only when all expected replies arrive; extra/
wrong kind, route, mismatch, malformed, peer reject, stale owner/
scope, timeout and incomplete capture fail closed.

## Verified evidence

15/15 actual Blood VM tests, 16/16 actual Blood optimized native
tests including full official 131072 ID parser boundary and above;
static check/lint clean. Three independent external-namespace opaque
Inventory, Plan and Review forgery attempts rejected by compiler.
9 actual compiled exact upstream Rust unknown-filter/shared-scope
request loop cases and 3 exact ordered response loop cases through
typed local stateless reference inputs, not a Rust-backed runtime.
46 exact fixture vectors, 102 staged source pins. Two actual archived
signed v0 ordinary transactions and one actual archived v1 coinbase
recalculated canonical full hashes and IDs independently; the
coinbase is a structural wire witness only, never considered
mempool-valid. The NotFound identity is explicitly a fabricated
diagnostic label. All P2P inventory/request/response envelopes are
reconstructed original protobuf fixtures, **not newly observed peer
traffic**. Genuine prior genesis capture used solely for local
authority scope. No public peer contact, node state writes, transaction
submission, signing, mining, funds or mainnet.

Reproduce using vectors.py with restored port root, exact pinned
upstream reference and Rust 1.95.0; stage.py with restored port root
env and empty scratch directory; run Blood check/lint txrelay,
VM -k pure and native release tests; separately copy
forge-denial.blood.txt into staged package as .blood and expect
three privacy violations, then remove. See VECTORS.json, STAGE.json
and VERIFICATION.json for exact tested inputs.

# TN10 transaction relay two-owner peer selection and service review

Pinned v2.3.0 source: RelayTransactionsFlow refuses actual relay when
not nearly synced, filters actual ordinary/orphan/accepted pool
status, acquires shared request scopes and receives exact ordered
Transaction or NotFound. A NotFound drops its request scope but does
not create an authenticated negative-cache entry. RequestTransactionsFlow
queries each requested ID with TransactionQuery::TransactionsOnly:
ordinary transactions alone yield content, orphan/accepted/unknown
entries yield TransactionNotFound. The exact original Rust serving
loop and Mempool get_transaction and TransactionQuery were compiled
with typed stateless fixtures: four ordered serving outcomes and three
query inclusion results. Original server handles duplicate IDs in
order; prior requester scopes deduplicate, so this diagnostic service
review observes normal requester's distinct ordered IDs only.

Two completed earlier opaque local request-lifecycle receipts, distinct
reported owner handles, same actual sealed genesis scope/generation/
source/lifecycle/protocol, later token and later inventory window, are
required for peer retry review. Exact earlier and later observed request
plan/response records are rechecked through existing typed logic; second
inventory decoded from raw via prior inventory parser. First NotFound
IDs get distinct second-observation states: unannounced, announced
but not requested (e.g. reported status filter), returned content with
exact full hash, or repeated NotFound. None establish local mempool
absence or acceptance. Actual upstream could interleave per-ID
release before prior batch finish; this bounded review intentionally
requires sequential complete receipts, not full concurrent network
peer selection. Owner handles and increasing diagnostic tokens are
not authenticated remote peer identities or proof they came from
the same live serialized registry. All authorization flags false.

Server-side diagnostic projection uses explicit **reported** pool
sets, no actual mempool query. Only ordinary ready ID may have a
Transaction response. If so, content must match exact canonical bytes,
ID and full hash from an earlier opaque completed observation with the
same local scope and time. No content can be invented from a caller
supplied transaction object. Multiple conflicting same-ID full
witnesses refuse ambiguity. Non-ready IDs must have NotFound even
if reported orphan or accepted. These are structural comparisons,
not authority to serve, accept, broadcast or infer absence. Actual
nearly-synced and current mempool state remain unverified.

12/12 actual Blood VM and optimized native tests, clean check/lint,
two expected private struct forge refusals. Seven actual compiled
Rust service/query events, 27 exact prior canonical wire vectors,
106 staged source pins. Genuine archived signed ordinary v0 content
with both canonical and full-hash checks; all new observations are
reconstructed original prior protobuf fixture context, no actual
peer connections. Reproduce vectors.py (pinned upstream and Rust
1.95.0), stage.py with restored BLOOD_RESTORED_PORT_ROOT, Blood check,
lint, VM/native on peerselection. Separate expected compiler forge
test. No external peer, signing, funds, mining, state writes or
mainnet.

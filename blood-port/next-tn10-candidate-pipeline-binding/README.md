# TN10 candidate IBD pipeline binding (historical source review)

Scope: an actual Blood VM/native checked **read-only join**, not an IBD
connection, block admission, scheduler, trusted-state update, or current
node. This uses the exact current24 captured public TN10 canonical archive,
prior native source/generation and body receipt. The proof of connectivity
is not supplied by this fixture. The source records are real; the header
and body protocol envelopes here are reconstructed.

## Pinned references

Rusty Kaspa v2.3.0, commit
`2607c4629fe3eddad4e957247c6955358fc96e04`. See the source ledger for
exact files: IBD `sync_headers` and `queue_block_processing_chunk` first
receive and validate headers, obtain each expected body's known header
from local consensus, and process with the requested ordered body.
`get_missing_block_body_hashes` requires an actual pruning point on the
selected chain. The header processor checks direct-parent statuses
(missing vs invalid), body processor requires each direct parent's stored
body status, and the dependency manager's `try_begin` waits for the first
currently pending direct parent. Completion of a task does not itself
mean successful validation.

The reference oracle compiles the *actual* three pinned relevant method
bodies and the official `BlockStatus` definition/methods with a small
bounded Rust store/task adapter (serialization and optional memory-size
derive removed only). It compares all 258 diagnostic status combinations
on actual A/C/target direct-parent IDs, and all 11 nonempty pending-parent
masks against the actual `try_begin`. Hypothetical status cases are
pure reference vectors, never injected into a node or used as authority.
This is not full concurrent scheduler parity; no duplicate-task queues,
completion/retry policy, virtual state, or storage writes are exercised.

## Actual source join

`kaspa.candidatepipeline.review(VerifiedBundle, inputs, header Observation,
body Receipt, expected)` requires the original current24 source pin and
an opaque preexisting body provenance receipt of the four exact source
bodies. It matches source row order, canonical bytes, fixed-nonce PoW,
direct parent hash identity, conditional selected ranking and original
ordered transaction IDs. The 23 returned header rows are re-encoded
using the official protobuf schema and actual acquisition decoder; the
low row (row0) is source-only, *not* a returned header or accepted local
anchor. Topological order of every known direct parent is checked. This
reconstructed range is not evidence that the complete authoritative
antipast/selected-chain traversal was returned in a real session.

The four actual bodies are rows 0,1,2,23 (7,14,1,1 transactions). Exactly
four original body receipts match canonical source header identity; only
three of those bodies match a header returned in this reconstructed range,
as row0 is the source-only low. The earlier actual persistent body23
210-byte file is independently rechecked. The row2 C body has two observed
earlier parent bodies A/B, but neither has authenticated status. The
target23's row22 direct parent has a header but no body in this receipt.
Every missing direct authenticated parent header/body status remains
unknown; `first_observed_pending_parent` is a diagnostic hypothetical
pending mask of observed body candidates, not a runtime observation.

The new receipt commits prior native receipt, source and generation,
previous source manifest, previous capture receipt pin, prior opaque
body receipt, acquisition code pins, exact header observation clocks/raw
frame hashes, exact canonical header IDs/PoW/parents, and all joined
body role IDs/transaction IDs. It is intentionally narrow and immutable.
The verifier rechecks the previously saved native receipt and physically
rechecks body23.bin, not every file of the previous 70-file durable state
again. The new review does not re-open the actual persisted authority.

Expected full source binding:
`374e82b8f08c67bad4e1a3f438a656e5c8c1df48bfca81e7d42fcbaf8f6bdb0f`.
27 known header direct-parent order edges, two observed ordered body
parent edges, nine required body-parent statuses remain missing (ordered
occurrences). All 24 rows' header parent statuses remain unknown; no
current proof, adopted processing pruning, complete authenticated DAA/PMT,
or UTXO/body/virtual state. No current authority or IBD body request is
permitted. We did not claim a positive archived accepted-state result:
the previous current24 records contain no authenticated non-genesis
predecessor state; substituting another historical network/profile would
not be a valid proof.

Native tests exercise full join, wrong expected receipt digest, a
structurally accepted reordered header response (C before B, preserved high)
and a structurally accepted partial range (target-only), both refused.
Reduced VM tests exercise one real original C header/body receipt refusing
current24 scope; the independent reference status and dependency tests
execute in both engines. Both check/lint clean and 4/4 tests per engine.
The reused fixture generator logs preexisting body-target and genesis
vectors; those two ancillary previous body-provenance tests are **not**
re-executed by this lane. Initial duplicate header package error was
resolved by byte-for-byte checking and using the identical nested prior
body package, not modifying any previous source.

## Reproduce

Use the pinned hydrated public archive from the previous current24
fixture, exact preserved body23, and Blood 0.0.22 / Rust 1.95.0:
```sh
BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 \
python3 -B blood-port/next-tn10-candidate-pipeline-binding/verify.py \
 --rust-root /path/to/pinned-rusty-kaspa \
 --hydrated /path/to/hydrated/blood-port \
 --body23 /path/to/capture24/split/consumer/body23.bin \
 --rustc /path/to/rustc --engine both
```
The script independently generates fixture requests/responses with
the official protobuf compiler, and stages a temporary isolated
workspace using previous pinned helpers and exact identical dependencies.
No peers, network, private keys, signer, mining, funds, or persistent
consensus writes.

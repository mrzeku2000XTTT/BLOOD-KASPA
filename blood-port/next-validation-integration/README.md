# Containing-block finality for the existing Testnet 10 admission pipeline

`kaspa.body_clock.review_tn10` joins the original admission review with the
original Blood transaction-timing predicate, in native Blood (not via Rust or
RPC). This fills the gap between a Merkle-bound, isolation-checked block body
and the *absolute lock-time* stage before contextual UTXO qualification.
It does not accept a block, expose a signing path, store state or implement sync.

The caller supplies the same canonical header/body preimages, claimed block ID,
clock, anchor, prior headers and pruning point used by
`kaspa.block_admission.review_preimage_tn10`. That existing code binds identity,
checks the ordered body/Merkle root and runs the bounded header pipeline.
No public API here takes a caller-supplied median time, DAA score, validity
Boolean, or previously constructed timing report.

After that binding, visit the exact ordered transactions, including coinbase.
Lock time zero needs no data. Below 500,000,000,000 compare with the *containing
header* DAA; at/above it use that same block's computed past median time, never
the wall clock or header timestamp. The comparison is strict. Otherwise every
input sequence must be u64::MAX; the first failing transaction/input ordinal
is reported. This is **absolute finality**, not the relative sequence lock or
coinbase maturity, which require actual prior outputs. No UTXO is synthesized.

Outcomes:
* Invalid header identity/body: stop; do not expose a clock verdict.
* Header rejection: stop. Missing verified context: return
  `WaitingForHistory(reason,timing)`. A zero-lock body can be checked without
  the missing historical state. `Checked(n)` inside this result is **not**
  permission to admit, relay, persist or advance. Nonzero locks without that
  context report the first transaction needing DAA or median time, even if
  all sequences are maxed (the Rust processor resolves its clock first).
* On the original pipeline's conditional partial pass, use its internally
  calculated DAA and PMT. `AnchoredSubsetOnly(timing)` preserves the
  original anchor/caches/local predecessor trust contract and all original
  parser/resource/scope limits. A nested timing failure is still a failure.
  No parent-body status check, coinbase schedule, script, UTXO, state-root
  authorization, or current-chain acceptance is implied.

The pinned upstream source is Rusty Kaspa v2.3.0 at
`2607c4629fe3eddad4e957247c6955358fc96e04`:
`consensus/src/pipeline/body_processor/body_validation_in_context.rs` and
`consensus/src/processes/transaction_validator/tx_validation_in_header_context.rs`.
The harness checks SHA-256 and compiles the unmodified Rust method bodies
with small in-memory types, a controllable time lookup and Rust's lazy cell.
It does not build an entire Rust node. Cases include the lock type threshold,
equality/one tick, very large integers, maxed versus mixed input sequences,
empty input vectors for predicate parity and the lazy missing-PMT path. The
separate Blood-only unavailable-DAA case is a stricter integration guard, not
a Rust rejection on a known DAA. Ten exact offline TN10 fixtures use the original
checked-in public capture, not synthetic current history. The linked repository
is the product dependency; Rust is only a regression-test dependency.

Run from this directory with Blood 0.0.22, Clang for the native backend, and
Rust 1.95 available on PATH:

    python3 -B verify.py --upstream /path/to/rusty-kaspa-v2.3.0 --native

Temporary workspace only; no public nodes, keys, spending, or mining. This
module is an importable consumer of the existing pipeline; it has not been
installed in the running daemon or validated against a synced local TN10 store.
Next integration: call it when a decoded body and its locally authenticated
candidate history are available, and keep the independent accepted-past UTXO
and pruning authority gates mandatory.

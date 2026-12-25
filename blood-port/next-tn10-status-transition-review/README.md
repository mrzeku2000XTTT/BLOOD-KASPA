# TN10 processor status-transition review

This is a bounded, read-only diagnostic and current-evidence refusal. It
does not assign authenticated block statuses, perform UTXO validation,
run a node, or write a status database. Its two separate entry paths
avoid confusing hypothetical processor outcomes with current authority.

## Diagnostic rules

Pinned official Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`.
`kaspa.statustransition.header_prediction` and `body_prediction` take
hypothetical known statuses and results of validation; these are not
validation evidence. They model the processor's write/commit intent:

- Known Invalid returns KnownInvalid without further processing; other
  existing header statuses cause idempotent return. Unknown ordinary
  header failures in isolation, parent relations or pre-PoW do **not**
  set Invalid. Failure in post-PoW does set Invalid. Successful header
  commit sets HeaderOnly. The already-authorized trusted path validates
  only isolation and computes GHOSTDAG; skips ordinary contextual
  checks. This module cannot authorize trusted processing.
- A body processor expects a stored own header status. The local
  preflight refuses absent status rather than panicking. HeaderOnly can
  advance on complete body processing to **UTXOPendingVerification**,
  never immediately UTXOValid. Bad Merkle root, missing parents and
  pruned-body error are explicitly retriable/body-only exceptions and
  preserve HeaderOnly; other errors mark Invalid. Pending, Valid and
  Disqualified have a stored body and are idempotently returned. An
  ordinary successful body processing would be eligible for a virtual
  task, which is only an intent (not an actual enqueue). A trusted
  body's partial contextual path is distinct.
- `virtual_prediction` models the forward selected-chain portion of
  `calculate_utxo_state_relatively`. Given a hypothetical valid initial
  diff point and contiguous selected-parent path, a known disqualified
  target returns the original point immediately. Reusing a stored
  diff advances the point; recomputation success proposes UTXOValid;
  failure proposes DisqualifiedFromChain. If the next selected parent
  differs from the last valid diff point, propagate disqualification
  without validating its UTXO state. The local review additionally
  refuses incoherent cached-diff/status labels, unavailable proof
  outcomes, Unknown/Invalid/HeaderOnly steps, and noncontiguous paths.
  The real Rust processor assumes that local stores are coherent;
  these extra local refusals are deliberately stricter. No hypothetical
  prediction can be converted into a current receipt.

The separate upstream pruning processor can downgrade a retained valid
status to HeaderOnly (pruning is not a generic monotone promotion).
Pruning/deletion, new pruning point import, reverse reorg diffs,
finality, actual UTXO/SMT verification, real virtual sink search,
connector/network, and durable status writes are outside this lane.

## Independent compiled parity

The oracle compiles the actual pinned
`process_header`, `validate_header`, `validate_trusted_header`,
`process_body`, `validate_body`, and
`calculate_utxo_state_relatively` method bodies verbatim plus the official
`BlockStatus` definition and methods (serialization/memory derive
removed only). The bounded store, validator-outcome, reachability,
UTXO-diff, notification and commit adapters record write intents in
memory; they **do not implement consensus validation or RocksDB**.
Official commit effects and ordinary virtual-queue predicate are
source-pinned, and adapter results compared. No claim of runtime
thread/commit/sink-search parity.

Actual archived current24 header hash IDs are used in 60 header cases,
40 supported body cases (trusted cases use successful, Merkle failure
and other contextual failure only), and 256 virtual forward cases.
The latter uses the conditionally selected original path
17→18→20→22→23, independently checked against the actual declared
blue-work/hash parent ranks. Its 256 status/cached-diff combinations
are hypothetical diagnostics: they are not an authenticated status
history, and incompatible hypothetical state histories are not
presented as genuine chains. The compiled method results and separate
expected model agree. Nine conservative virtual preflight controls,
plus absent body-own-header refusal, are also tested on Blood.
This is a status branching proof, not actual UTXO recomputation.

## Real current24 evidence stays blocked

`review_join` consumes the previous immutable opaque
`kaspa.candidatepipeline.Receipt` only. It requires exact original
source24 pin, generation, canonical previous join digest, and complete
previous blocked-scope flags. It accepts no caller-supplied statuses or
hypothetical verdicts. It seals a new immutable review bound to that
receipt, the source/generation, exact processor source pins, all 24
original IDs, source order, header/body evidence distinction, exact
conditional selected parents and explicit missing status rosters.

Expected receipt:
`251cc4c5a90b1438f872069a99d2d5c12b79f5f1fd209d7518a8aaa3f1b60a95`.
All 24 rows remain Unknown; the four observed body payloads are data,
not local body status. There are **35 required header-parent status
occurrences**, **9 required body-parent status occurrences** across
the observed bodies, and zero actual status writes. Each header/body/
virtual transition remains blocked. Every row still lacks authenticated
past and processing pruning, complete authenticated DAA/PMT and current
proof. Wrong digest refused; `current_authority` always refuses.
No positive current status is invented. Earlier trusted archive
evidence from another network is not substituted.

The native test reconstructs the exact previous opaque join through
the verified acquisition/header/body source helpers; unchanged original
body23.bin is physically rechecked. The VM uses reduced actual C source
as a cross-scope refusal, not a complete current24 receipt. The earlier
body and genesis fixture generator's ancillary log messages describe
computed previous vectors, not new independently executed proofs.
All projection cases run on both engines. Compiler/lint and test logs
are preserved.

## Reproduce

Use Blood 0.0.22, Rust 1.95.0, official protobuf compiler and existing
exact hydrated public capture (previous lane's reproducible staging):
```sh
BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 \
python3 -B blood-port/next-tn10-status-transition-review/verify.py \
 --rust-root /path/to/pinned-rusty-kaspa \
 --hydrated /path/to/hydrated/blood-port \
 --body23 /path/to/capture24/split/consumer/body23.bin \
 --rustc /path/to/rustc --engine both
```
Temporary isolated build only. No public dial, current import, keys,
signer, funds, mining or state mutations.

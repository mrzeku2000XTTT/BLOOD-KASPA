# Offline bounded block-processing queue (v0.10)

A deterministic, single-worker **laboratory scheduler** for ordinary Kaspa
header/body processing dependencies using the actual Blood block-admission
subset. It is not the concurrent upstream worker implementation, a real
orphan pool/network service, a status database or full block acceptance.

## Public interfaces

- `new_queue()` creates a private in-memory queue. `submit_header(raw,id)`
  accepts canonical header hash-preimage bytes only, parses the actual
  canonical header, checks its exact claimed hash, and extracts direct
  parent identities. Hash-keyed identical duplicate submissions are
  idempotent: one entry, one stored header, one byte count. Malformed
  header/claim, mismatch, conflicting bytes under one ID or exceeded
  local capacity do not mutate state.
- `submit_body(id,preimages)` adds one ordered canonical transaction body
  candidate to a previously registered header. It runs the real bound-body
  check immediately, using the exact header's own Merkle root and fixed
  TN10 body limits. Identical duplicate submissions do not repeat work
  or change retained bytes. A candidate that fails Merkle root (or is
  unsupported/malformed) can be replaced. A previously accepted body, or a
  supported nonretryable body-rule rejection *after* the root gate, is
  retained as bound to its committed header; an unrelated body cannot
  overwrite it. Empty body submissions are rejected as malformed requests;
  a header without a submitted body is a header-only queue entry.
- `note_trusted(id,Known::{Header,Body,Invalid})` explicitly records an
  **externally authenticated** known-status witness. It is a trust boundary,
  not a peer authentication mechanism or automatic result of validation.
  Header→Body or explicit Invalid may advance an existing witness; duplicate
  status is idempotent. Invalid is terminal; Body→Header downgrade/pruning
  is unavailable. These witnesses are not authoritative Rust DB writes.
- `dependencies(queue,parents)` checks actual known-status witnesses in
  declared parent order. Direct invalid parent overrides earlier missing
  headers as in upstream. Absent header is missing; known header without
  body preserves separate missing-body dependency. Reports both ordered
  missing lists when no invalid status exists.
- `ready(queue)` returns task IDs in deterministic arrival order. A hash
  still queued as a local direct parent defers the child, even if the child
  arrived earlier. Once its pending group attempt completes, the child
  can be re-evaluated; failed parent attempts do not automatically become
  authenticated invalid statuses. Orphans become ready when all known
  header dependencies arrive or trusted invalid status is observed.
  Body-waiting entries become ready when parent bodies are known or
  invalidity is observed. New invalid status also requeues previously
  context-blocked entries. Context/history/resource failures need explicit
  new information and manual re-evaluation, not a self-spinning loop.
- `attempt(queue,id,now_ms,anchor,previous,pruning)` runs a single explicit
  processing attempt (returns None for missing ID or queued direct parent).
  It checks that supplied anchor and every previous header are present
  with trusted known status. The actual anchored pipeline still requires
  canonical full previous headers, complete inherited caches and complete
  common-past context; an ID/status note alone is never an authentication
  of the full history. For unavailable trusted scope, it passes a bounded
  explicitly incomplete anchor into the actual header pipeline to obtain
  a real unavailable-context outcome, not a fake caller-derived result.
  Header-only entry uses `kaspa.header_pipeline.check_tn10` directly;
  body-bearing entry uses `kaspa.block_admission.review_tn10` with the
  same immutable header and retained ordered body.
- `status(queue,id)` exposes local phase, attempt count, current direct
  dependency report and actual last header/body diagnostics where available.
  `known`, `count`, and `used_bytes` are read-only queries.

## Processing stages and exact limits

The existing header pipeline first performs actual identity/PoW isolation,
then anchored context. Isolation refusal precedes the dependency outcome
(as the ordinary Rust header rule ordering). The queue's local phase
distinguishes known invalid, isolated rejection/unavailable proof, invalid
ancestor, missing headers, unavailable trusted context, contextual rejection,
successful header subset awaiting body, body retry/rejection, parent-body
wait and **AwaitingFurtherValidation**. The last phase requires the actual
header subset partial pass *and* body isolation acceptance and known parent
bodies. It deliberately does not represent Rust's StatusUTXOPendingVerification
or UTXOValid: contextual body coinbase/subsidy/lock-time requirements,
UTXO/script validation and status persistence still need implementation.
A local partial/rejected result **never creates a trusted known header/body
or authoritative invalid record**. Only explicit externally trusted
status notes alter those witnesses. In particular, local header isolation
errors are not automatically propagated to descendants as permanent
invalidity; pinned ordinary processing does not persist every pre-context
error. A direct authoritative invalid parent blocks that child. No
fabricated transitive invalid statuses are inserted.

Pinned body processor has explicit retry exceptions for BadMerkleRoot,
MissingParents and PrunedBlock. This module models the Merkle/body
replacement and missing dependency behavior; it does not implement pruning
or a PrunedBlock state transition. Malformed/unsupported local body domains
are never declared network-invalid. Unknown/currently unsupported context
cannot progress through the full-status gate. Header and body phase
classification is a bounded simulation, not a claim of exact asynchronous
ordering or durable hash-group Futures/subscribers from Rust.

Local retention bounds: 128 queued headers, 256 externally known status
witnesses, 64 KiB canonical header, at most 16 direct parents for scheduling,
128 supported transactions per body, 64 KiB each, 1 MiB canonical aggregate
body, 16 MiB total retained header/body bytes. The underlying validators'
more specific input/activation/graph bounds remain active. Retained-byte
counter excludes small metadata/result objects and transient compiler/validator
allocations. Trusted-context staging additionally checks parent header byte
caps and cache record widths/counts before cloning. No eviction, persistence,
threading, networking, mining, signing, or wallet interactions.

## Verification

- Independent Python canonical source/vector checks for three unchanged
  public same-block TN10 fixtures (22 total transactions). Actual integrated
  attempts show correct body isolation and header PoW success, followed by
  explicit missing ancestor context. Registering known parent IDs schedules
  retry; still no actual complete ancestor/window context, so the result
  remains blocked. An externally known invalid direct parent overrides an
  earlier missing parent after actual isolation. Header-only attempt
  also runs genuine header isolation. If trusted scope is absent, the
  real context result is UntrustedAnchor.
- Wrong complete public body supplied against a different actual header
  root: precise BadMerkleRoot, then accepted correct replacement with exact
  retained-byte accounting and idempotent duplicates. Attempt still fails
  closed at missing context; accepted body cannot be overwritten.
- Twelve independently generated Python parent-status vectors compare
  missing-header/body list order and invalid precedence. Synthetic
  content-addressed child arrives before both queued parents; deterministic
  task queue defers until the parents' actual zero-target isolation attempts
  refuse them. The child then becomes ready; no failed attempt is promoted
  to an invalid trusted predecessor. Those synthetic headers deliberately
  have zero target, not generated PoW.
- A canonical independently root-bound synthetic non-coinbase body rejects
  FirstTxNotCoinbase; replacement cannot silently change committed body.
  Its proof is not evaluated. Stage-reducer-only tests construct component
  results to cover awaited body, parent bodies, retry, rejection and
  further-validation gate: not a fixture of actual full consensus or valid
  proof.
- Width/identity/oversize guards fail without partial queue mutation;
  trusted witness capacity, monotone status, terminal invalid, explicit
  retry count and known invalid stop behavior tested.

The test harness uses the existing actual public proof and body validators,
not simulated successful validation. Complete authenticated current public
history is unavailable, so there is intentionally no positive actual
header-context/full admission fixture. Further-validation phase is a
classification witness only until real complete context/remainder exists.

Reproduce using verified Blood 0.0.22 / native Clang 19.1.7:

```sh
python3 generate.py --check
export TMPDIR=/absolute/private/workspace-temp
bash test.sh
```

Fresh source-only common workspace stages original header/body admission
dependencies; the two byte-identical target helpers are verified by
`cmp` and included once via the temporary DAA dependency manifest. Test
dependency manifests are trimmed only in the temporary workspace. Existing
source packages remain unchanged. See fixture-manifest.json and
VERIFICATION.md for measured results.

## Pinned primary references

Rusty Kaspa v2.3.0 commit `2607c4629fe3eddad4e957247c6955358fc96e04`:
- `consensus/src/pipeline/deps_manager.rs`: pending hash group, dependent
  retry, ready parent sequencing and per-hash queue;
- `consensus/src/pipeline/header_processor/{processor,pre_ghostdag_validation}.rs`:
  ordinary header processing, known-invalid gate, direct parent existence
  and invalid-parent precedence;
- `consensus/src/pipeline/body_processor/processor.rs`: header-only gate,
  body rejection exceptions BadMerkleRoot/MissingParents/PrunedBlock and
  body commit;
- `consensus/src/pipeline/body_processor/body_validation_in_context.rs`:
  parent-body existence rule, coinbase and transaction header-context rules;
- `consensus/core/src/blockstatus.rs`: actual header/body status membership.

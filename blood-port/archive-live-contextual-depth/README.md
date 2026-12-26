# Actual same-running archival contextual depth gate

This is an additive staged gate inside the already verified native
`archive-live-ibd-state-loopback` client. The producer and all wire transport,
ordinary header/body validation, full accepted-state replay and journal
primitives are unchanged. This overlay neither implements another
transaction processor nor authorizes any current-network block.

A successful isolated native bidi h2c exchange receives the original
456-event proof/trusted/UTXO and ordinary body sequence in one process.
The prior opaque wire Review, exact in-memory Whole, pointer-bound verified
proof/trusted/UTXO View and full body/state Complete are required. Before the
existing archive state writer is called, the overlay reconstructs contextual
depth and selected-chain membership from the independently exact 3,056-header
original Custom450 **skip-PoW** archive. Received field41 envelopes and seven
full trusted entries are bound to canonical original source bytes and the
independent observed capture pins. The state is still the existing archive
206→320 journal, not public synchronization.

## Correct boundary between trusted overlap and new headers

The original point206→high320 selected chain has 42 vertices (41 edges).
Walking each selected-chain block's all-blue merge set, excluding the point
past, derives the exact 115-body/header antipast order. Independently check
that its set equals high past minus point past, and that actual received
canonical headers are identical. The transfer-order list is not the
dependency-order list; every original parent must be in point past or the
complete received set at an earlier original row.

Six original trusted anticone entries (204,205,207,208,210,209) appear in
the actual ordinary header/body transfer too. They have **zero** parents
in point206's future and are verified trusted overlap, not newly admitted
ordinary headers. The 109 remaining received rows all have at least one
actual DAG-future parent relative to point206. Five of those
(212,214,216,217,218) have a valid DAG-future parent but their selected
chain excludes point206. In this historical witness, all 109 new
contextual calculations result in ORIGIN for both depth roots (point
distance or selected-chain exclusion). ORIGIN is not a valid live block
status.

The pure opaque `RangeDepthReview` only certifies exact archival reference
context; `range_ancestor` offers DAG and selected-chain ancestor diagnostics
inside point+received range, rejects out-of-range rows, and never claims
finalized/valid status. The private same-running coordinator joins this
reference to actual wire, proof and body/state Complete before the original
archival writer. For example, actual point206 is a DAG ancestor but not
selected ancestor of row212, point206 is both for high320, and row204 is
a DAG ancestor but not selected ancestor of high320.

The original 3,056 rows and prior independent strict backwards depth
oracle are reused, not a fabricated current processing state. This explicitly
uses a complete original archived reference supplement; it does **not**
repair current missing history, guarantee a real node's runtime finality,
generalize this proof-specific admission claim to other ranges, or authorize
a state write by presenting a diagnostic report. No current point/accepted
status capability can be minted.

Two actual previously captured Testnet-10 full-PoW source headers are
parsed by the existing checked current geometry source. Both declare
pruning point
`640d362f902a8e47d751f41114261adf63347495ca829e9324a64de54d7177a5`,
which is absent from that capture. `current_pruning_notice` reports precisely
that missing point plus unauthenticated local status; `request_current_depth`
refuses with MissingPruningAuthority. This negative is exercised in VM
and native.

## Reproduce

Blood 0.0.22, clang/LLVM 19.1.7 configured, Python 3 and protoc, Linux
user/PID/network namespaces. Run `./test.sh`. Existing bounded absent-only
materializer restores the exact original source, and `generate.py --check`
uses the previous independent source oracle and **actual** prior observed
same-running capture bytes. It writes no replacement wire. The stage
validates exact prior source and dependency ledgers, then adds this package's
pure source and narrow mandatory gate to a fresh temporary workspace.
Previous files aren't edited. The native producer is compiled from the prior
frozen network source; the consumer links the added gate in that same
running process. External checks reject forged range and current handles,
sealed fields, and the private write-side helper. The native runtime reuses
the independent existing raw-wire/protocol/PID and physical journal oracle
on a new isolated connection with no public peers. No transcript file is
supplied to the client. Reported exact raw events are byte-identical to
the previous public archived raw artifact; this package keeps the small
independent range receipt and new runtime report rather than duplicating
the existing 456 raw response frames. No two-store atomicity, current
adoption or runtime-valid-status claim.

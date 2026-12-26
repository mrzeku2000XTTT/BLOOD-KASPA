# Actual native archived accepted-parent event and orphan promotion

This is a separate bounded in-memory lifecycle for original Custom450
archive blocks (skip-PoW fixture), not the prior late durable pool wrapper,
a current node, an observed historical mempool, or a new storage engine.
It never writes actual UTXOs, submits/broadcasts transactions, signs data,
creates keys, invokes external peers, or authorizes real/current funds.

The existing 4996→5000 archival durable pool had no genuine absent-input
promotion; its physical store intentionally binds only 4994/4996/5000.
Here a genuine earlier 688→691 new-block acceptance drives the pool
**automatically**, with distinct accepted source and own-body semantics.
This is still an archived verified selected-child event, not a new
live block producer or network sync.

## Native lifecycle

- Open an opaque original selected-boundary and complete matching UTXO
  availability state. Observe an original canonical raw candidate through
  the existing fixture mempool validator (RBF forbidden). Missing
  authenticated input is an orphan; if its producer is already ready but
  its output has not become rooted, retain a separate deferred
  WaitingRootedParent queue entry. Do not assign the upstream
  provisional UNACCEPTED_DAA_SCORE or make an absent UTXO spendable.
  Reserve exact input references across the bounded local observation
  roster, reject duplicates/accepted IDs, and keep all local candidates
  immutable. Initial invalid signature/immature/policy failure is not
  silently inserted. Caps: 32 observed candidates, 8 MiB tracked canonical
  bytes, four actual linked supported original proof events.
- accept_promotion_child consumes the actual canonical selected child
  body/header and exact ordered original merged bodies. It calls the
  existing Blood historical indexed consensus verifier **inside the event**,
  which recomputes exact canonical identities/body Merkle, validates source
  and child-own input contexts/signatures, derives the accepted source
  state and checks its original header UTXO root. No external receipt or
  boolean issues acceptance. FullState is reconstructed from the new
  complete original rooted state.
- Independently apply the selected coinbase and each verified source's
  entire accepted add/remove batch to an exact typed map, validating every
  consumed record, output uniqueness, counts and the complete new record
  list. Precheck a batch before mutating even the disposable map. Verify
  all tracked input transitions against authenticated before/after records
  and original source diffs; a newly present input must have an exact
  addition witness, a consumed one exact removal, unchanged present
  record must match byte-for-byte. Record source row/block/ordinary tx ID
  and original full witness hash (or coinbase source where applicable).
- Rebuild the fixture pool from the new complete state and verified
  observed source acceptance registry. Each candidate is reevaluated via
  the real signature/maturity/fee/mass path; a previously missing or
  deferred candidate is only promoted when a required input actually
  became authenticated available. Populate every exact ordered UTXO
  record, reconstruct its real signing digest, and **re-verify the
  existing public signature**, without creating any signature. Output
  fee, normalized, compute/transient and storage mass. Retain invalidated
  candidates explicitly as rejected with precise refusal, no population
  or fee claim. Unrelated missing orphans remain missing.
- Accepted IDs are removed from the fixture ready/orphan sets and retained
  in the observed acceptance registry with actual archived full hash
  and a witness-match indicator. A source tx's accepted ID is not the
  new child block's own verified-but-not-yet-applied body. The new block's
  own spend list is separately exposed as verified unapplied, without
  adding these own IDs to the acceptance registry.
- Rollback only the last actual observed proof to the prior opaque
  boundary (or original root), independently replay the forward record
  delta against both roots, expose inverse per-input membership changes,
  reconstruct the prior acceptance registry and reevaluate all tracked
  observations. Redo uses the exact same original child proof afresh.
  Revisions and report changes are local review counters, not a persisted
  active node generation. The tested root and quantity are exact, not
  permission to accept a general reorg. No arbitrary root setter.
- A readiness queue is the existing fixture's validated rank order;
  no block template or live relay is produced. All current-admission
  flags remain false. Prior source packages immutable.

## Real archive evidence

Independent Python reads the exact original compressed corpus SHA
b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970,
recomputes the relevant real original headers/body Merkle, independently
reconstructs both complete 1158/1164 UTXO commitments and reapplies
10 actual additions and 4 removals. All four signed accepted sources'
signatures, digests, fees and mass checked from original source plus
actual consumed records. Exact accepted source order 688,690,687,689,
fee total 5, masses storage1690/compute7732/transient4848.
Row691 own ordinary body is signature-verified in context but unapplied.

The original source694 signed descendant spends source689 output1.
At root688 (DAA686) this is genuinely absent; parent in ready pool
cannot satisfy it. At root691 (DAA690), the actual accepted source689
creates that output: 10,999,999,999 sompi, noncoinbase, original P2PK
script. Independently recomputed signing digest
c0c54357d4fb595447c784be9c377d37583a753804159f95eb30ce2350588dc1,
fee2 sompi, normalized/compute2036, transient1264, storage0. The
unchanged original signed candidate actually passes in native Blood.

| Event | Root row | Ready | Orphan | Accepted tracked | Revision |
|--|--:|--:|--:|--:|--:|
| Original observation | 688 | 5 | 2 | 0 | 0 |
| Verified child acceptance | 691 | 2 | 1 | 4 | 1 |
| Observed proof rollback | 688 | 5 | 2 | 0 | 2 |
| Verified child again | 691 | 2 | 1 | 4 | 3 |

The independent unrelated original source1984 input is absent at both
roots, source710 remains ready, four formerly ready source IDs become
accepted, and only the source694 orphan promotes. Parent-first deferred
arrival order also genuinely promotes after actual child acceptance.
A separate negative bit flip in the old public orphan's signature
cannot be evaluated at the missing-root stage and is rejected after the
real parent output arrives; no promotion, population or known fee
is reported. The original child-691-own source is immature at root688
and refused; after child acceptance its still-unapplied spendable input
is independently verified and the candidate can be ready but not
accepted. Wrong merge order, tampered child header, duplicate,
observed-accepted re-ingress, wrong root and repeat stale child events
are refused. Original session remains unchanged through all projections.

The source receipt, actual native test and pinned source stage capture
these checks. VM 1/1 exact preflight/no-disposable-map-mutation negative
cases, native release 2/2 (the pure VM test and the explicitly run real
accepted-parent event/rollback/redo test), check/lint clean, positive
external public query and four intentional compiler privacy refusals.
Pinned Blood0.0.22 native LLVM/Clang19. No live node, mainnet, current
TN state, public peers, signing or private keys.

## Reproduce

Fetch public original sources and corpus with
`python3 blood-port/cli-replay/fetch_public_corpus.py`, then
`bash blood-port/archive-orphan-promotion/test.sh` with verified local
Blood0.0.22 and LLVM/Clang19. The runner reconstructs exact independent
source/digest vectors, stages existing source packages (manifest pins),
runs the pure VM test and both release-native tests with the distinct
filters, and runs compiler-only visibility probes in disposable isolated
scratch. This is no claim of live pool mutation, durable journal replay,
or production performance, and it does not duplicate a full 5000-row
native replay.

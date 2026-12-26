# Offline exact RBF, duplicate and descendant-removal review

Blood-native policy diagnostics over original public archive authority and
separate synthetic conflict descriptors. This does not replace, insert, or
broadcast a real transaction, create any signature, spend real funds, modify
the original pool/accepted registry/UTXO store, or authorize a current
network mempool. Prior frozen lifecycle and priority packages are unchanged.

## Verified reference behavior

- Original pre- and post-validation check accepted ID before duplicate
  main-pool ID. On duplicate, do not treat a same-ID changed full hash as
  a distinct candidate. Existing orphan IDs are separate from this main
  duplicate gate.
- The previous-outpoint owner index searches incoming inputs in order,
  skipping the same transaction's ID and emitting only the first
  conflicting outpoint **per distinct existing owner**. One owner
  spending two outpoints counts once. The first conflicting owner is the
  returned replacement ID, not necessarily the owner with the maximum
  rate. This is independent of descendant removal count.
- Forbidden rejects the first conflict. Mandatory requires exactly one
  distinct owner. Allowed computes the maximum current fee/mass ratio
  across all owners; execution validates **every** owner before doing
  any removal. Compare binary64 ratio strictly greater, not absolute
  fee, integer cross-multiplication, nor an approximate tolerance.
  The source implementation validates all conflicts even though a
  comment in the enum describes the first. A late rate failure leaves
  the whole projected original pool intact. A mathematically greater
  fee rounded to the exact same binary64 rate fails.
- Separate count-only policy validation for an orphan/missing-context
  path is not full threshold comparison, signature validation, or
  replacement. Original low-priority orphan RBF is Allowed, high
  priority Forbidden; Mandatory orphan submission is excluded by the
  original caller. Missing calculated economics cause the same source
  double-spend error; our diagnostics distinguish where the value was
  missing. Before-context and execution results are distinct.
- On successful synthetic projection, each conflicting root is removed
  with all same-pool descendants regardless of priority; overlapping
  closures are deduplicated, and the original first-owner result is
  retained. Orphans referencing removed main-pool parents do not gain
  authority and remain separate; the original same-pool BFS starts
  only when its root is present. Pending direct inputs referencing a
  removed producer are explicitly reported. No pending transaction
  is inserted or claimed valid.
- Original post-validation conducts RBF before capacity preflight.
  One synthetic control verifies the documented rare capacity rejection
  after an RBF removal: the diagnostic projection retains that removal,
  while the original input model is unchanged. Another control verifies
  enough space. Estimated memory bytes are supplied synthetic controls,
  never archive wire length used as Rust heap-memory estimates.

## Original archival evidence

Independently scanned the three exact SHA-pinned public original Go-reference
corpora: 223 and 4,789 ordinary transactions (no-tx corpus 0), 5,012 unique
previous outpoints, **zero repeated previous outpoints**. These fixtures
therefore do not provide a genuine two-distinct-signed-transaction conflict
pair. No replacement-positive signature is fabricated.

Nine archival descriptor reference cases, then actual native Blood rechecks
against original sealed root688 (DAA686) and root691 (DAA690):

- Empty pool and distinct original signed transaction at root688: actual
  signature verification, normalized fees, input availability;
  Forbidden/Allowed no conflict, Mandatory no double-spend rejection.
- Same original tx identity already in the pool: duplicate even after a
  **negative-test bit flip** in an existing public signature changes the
  full hash but not the ID. That is not a newly generated valid signature.
  The corresponding bit flip on the independently distinct candidate
  fails actual cryptographic verification.
- Genuine original descendant source694: missing parent at root688, then
  parent source689 is present only in ready pool. Report authenticated missing
  or awaiting rooted-parent context, not provisional/spendable outputs.
- Actual child691 proof accepts the real parent, caches four accepted IDs.
  Replaying the accepted parent refuses before context validation. The
  unchanged original signed descendant then verifies against the actual
  new root and the prior sealed orphan-retry gate produces a single genuinely
  ready entry. No synthetic parent or signature. None of the original
  model or acceptance records are modified by RBF diagnostics.

The independent Rust comparison uses these actual IDs/input/mass descriptors
and synthetic conflict graphs, not the real Rust chain or cryptographic
engine. Blood separately performs the real archived availability/signature
validation. Twenty-one controlled graph cases cover first input order,
multiple outpoints per owner, first return/max threshold, overlapping
descendants, high priority descendants, atomic failure, equal/lower rates,
binary64 rounding, unavailable economics, missing-context count-only,
duplicate/accepted precedence, no-conflict behavior, and post-RBF
capacity failure/success. Original replace_by_fee/outpoint-index methods,
duplicate/accepted validators, actual root-removal orchestration,
same-pool BFS/updated orphan handling and capacity selection are compiled
from pinned source with a small std fixture adapter. Visibility declaration
is adjusted from pub(super) to pub(crate) in scratch; the local formatting
shim for the original log-only transaction ID message does not change
policy. No upstream Rust source or executable is included. This reference
adapter does not implement complete Rust node or UTXO/durable transaction
operations. Rust 1.85.1 with its original let-chain feature enabled is used
only for offline reference compilation.

All 30 exact Rust-to-independent-Python oracle cases match ordered conflicts,
first owner, threshold bits, status, descendant removal set/retained IDs,
and capacity result. Blood check/lint zero, VM 1/1, native release 2/2 and
four external privacy probes reject private projection/issuer/owner scan or
sealed scope access. Tests also require the original input pool to stay
unchanged. Archive positives are only signed nonconflict checks and genuine
after-parent promotion; all positive conflict/removal outcomes are controls.

## Reproduce

From repository root run
`python3 blood-port/cli-replay/fetch_public_corpus.py` to fetch only
the pinned public source/corpora. Use Blood 0.0.22 with native Clang/LLVM 19.
Run `bash blood-port/archive-rbf-policy/test.sh`.
Default independently checks all source files and the committed Rust oracle;
`RERUN_RUST=1 RUSTC=/path/to/local/rustc bash .../test.sh` additionally
compiles exact original method bodies in fresh scratch with no Cargo or
network. Existing frozen packages and user state remain untouched.

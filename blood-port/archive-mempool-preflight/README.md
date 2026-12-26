# Original bounded mempool pre-validation ordering

Separate native Blood read-only admission preflight comparison. This tests
original Rusty Kaspa v2.3.0's actual
`Mempool::pre_validate_and_populate_transaction` as one ordered routine,
rather than merely combining independent eventual RBF and orphan outcomes.
It does **not** issue transactions, accept current state or claim that
successful preflight constitutes consensus validity.

## Behavior

The pinned original ordering is:

1. Reject a coinbase transaction, then consult accepted-ID cache,
   then the main transaction pool duplicate ID. A duplicate known only
   to orphan pool is not rejected by this method. No calculation happens
   if one of the first three gates refuses. Same-ID original witness
   mutation also hits the cache/duplicate gate before mass or signatures.
2. Call original consensus non-contextual mass calculation. Its
   `validate_transaction_for_non_contextual_masses` performs only
   input/output count caps and version-tagged SigopCount / ComputeBudget
   checks. **It does not run full consensus isolation**: noncoinbase
   no-input, duplicate-input, zero-value-output and future-version examples
   can pass this specific stage. Their later consensus checks are
   separately required. Exact deterministic estimated serialization
   proxy (not actual wire byte count), 1 gram per tx byte, 10 per
   script-public-key byte including version, 1000 per v0 sigop, 100 per
   v1 compute budget, transient 4× estimate; include v1's additional
   input compute-commit bytes, covenant output field bytes and payload.
3. Original gas, compute then transient limit checks, regardless of
   accept-nonstandard flag. Next original output script version and
   standard class checks in output order, skipped only when explicitly
   nonstandard-allowed. Standard classes are exact P2PK Schnorr,
   P2PK ECDSA, and P2SH script-byte shapes. No input script execution
   yet. The default source limits reflect pinned current 10-BPS profile;
   explicitly smaller numeric fixture limits control boundary cases.
4. Determine exact original RBF *constraint*, not replacement execution.
   Forbidden rejects first owner; Mandatory requires exactly one
   distinct owner; Allowed returns maximum original f64 fee/mass
   threshold over unique owners in pending input order. A missing owner
   fee/mass refuses only after earlier gates. No mutation or comparison
   to an unvalidated incoming fee.
5. Populate from existing main-pool parent outputs in input order:
   overwrite an already filled slot for a known output, preserve
   unknown-parent prefilled data, mark new slot UNACCEPTED_DAA_SCORE
   and noncoinbase, reject impossible index. An error does not return
   the original partially modified transaction. Blood provides a
   local diagnostic failing input index and earlier computed threshold,
   but does not present this as original returned transaction. Positive
   preflight returns the pending slots and requires subsequent consensus
   validation.

`review_control_preflight` supports bounded explicit descriptors (up to
16 inputs/outputs, 64 main and orphan entries, 128 accepted IDs),
no fabricated transaction signatures or wire identities. It preserves
exact original precedence while bounding all inspected sizes and
numeric arithmetic; input/output count-limit tests use smaller
configured reference caps. Public synthetic control descriptors cannot
be routed into archive scope.

`review_archive_preflight` consumes prior opaque actual
PromotionSession and original exact canonical raw input bytes. Computes
original ID and full hash before the first accepted/duplicate gate;
does not call stricter existing Blood prepare until preflight succeeds.
Uses actual archived ready/main owner outputs and accepted registry.
A second, separate rooted review then requires full canonical
isolation, authenticated membership, original signature, maturity,
fee and contextual/storage mass via previously verified Blood functions.
Reports actual root, exact original full hash, rooted input count,
verified rank or explicit refusal. Provisional parent output is never
authenticated merely because a slot was populated. The archived raw
adapter is bounded to the existing canonical parsed/typed transaction
scope; arbitrary new covenant or unsupported encoding is refused.
Positive rank is contextual/signature evidence only, not execution of
RBF, post-validation, fee-rate replacement, or pool insertion.
Prior immutable state is never changed.

## Genuine archived evidence and tests

38 independent Rust/Python comparisons: 27 bounded synthetic controls
and 11 genuine public archival descriptor cases using original
Custom450 row688/691 signed transactions and original row688 coinbase.
The original compiled reference runs the prevalidation method and
exact original helper bodies for accepted/cache/duplicate, consensus
mass-only count/commit checks, non-contextual mass and size estimate,
gas/compute/transient limits, output standard classification,
conflict owner rate and constraints, and provisional population.
The reference compiles those pinned Rust source methods in an isolated
std adapter with explicit fixture fields and bounded map/fee state;
actual original tx signing/consensus/node services are not run.
Input signature sizes are supplied to original Rust mass function as
metadata, with actual original bytes checked in Blood. It compares
first error, error index where original returns one, calculated mass
stage, first failed RBF owner, positive threshold bits and returned
exact slots. Blood additionally verifies diagnostic stage/slot
comparisons, existing strict-versus-permissive classification, and
actual authenticated original IDs/full hashes.

Concrete original signed cases:

* Row688 original coinbase body is rejected immediately. A genuine
  source687 at root688 passes original preflight and verifies fee1,
  compute1624/transient1056, storage1667/normalized1667. Strict
  standard output checks still pass preflight; later strict relay
  rejects fee1 below 162400 sompi. No new fee quote or transaction.
* Source689 ready in main pool is duplicate before mass; its altered
  public original signature bytes have unchanged ID and changed full
  hash, so duplicate or accepted cache rejects before mass. The same
  altered source with no duplicate/accepted cache passes original
  preflight, then separate rooted signature verification refuses.
* Source694 original descendant in orphan pool is not a preflight
  duplicate, and remains missing rooted input. With original source689
  ready in local main pool, its input slot is provisionally filled:
  exact 10,999,999,999 sompi, source689 output1, DAA u64::MAX;
  authenticated input count0, AwaitingParentContext.
* At actual rooted child691 (DAA690), source689 is genuinely accepted
  and source694's unchanged original signature can validate against
  rooted input with fee2 and normalized mass2036.
* Child691's own original source transaction is not accepted just by
  its presence in that block's original body. At old root688
  (DAA686) its coinbase input is rooted but immature (198<200), so
  preflight succeeds and stronger rooted review refuses maturity.
  At verified child691 DAA690 and maturation202 it passes strong
  contextual check. Distinct genuine original transactions do not
  form a conflicting signed pair; synthetic controls alone exercise
  multi-owner threshold/RBF precedence. No new signatures made.

Pinned source and independent comparison report in
`preflight-oracle.json`. No full live node, actual pool mutations,
signing, custody, production funds, broadcast, mining job, nonce
search, or public network access.

## Reproduce

    python3 blood-port/cli-replay/fetch_public_corpus.py
    bash blood-port/archive-mempool-preflight/test.sh

For freshly compiled original source comparison:

    RERUN_RUST=1 RUSTC=/path/to/local/rustc bash blood-port/archive-mempool-preflight/test.sh

Blood0.0.22, LLVM/Clang19, Python3, Linux unshare; original Rust
reference 1.85.1 with local let-chain compatibility for pinned source.
No older package changes or shipped native binary.

# Original ordered mempool post-validation, logical staging only

A Blood-native bounded post-validation comparison of the **whole
original Rusty Kaspa v2.3.0** `post_validate_and_insert_transaction`
operation. This composes the earlier tested preflight, RBF, capacity,
dependency and orphan rules in their actual order. It is not live
admission; all operations return a disposable diagnostic projection
of an immutable prior local fixture state.

## Original order and consequential distinctions

* Recheck accepted-ID cache, then main pool duplicate before consuming
  supplied consensus callback success/error; these gates also catch
  race cases after the earlier non-atomic preflight. Another consensus
  error returns immediately, before storage policy or RBF.
* Missing-outpoint result: forbid orphans if requested, then count-only
  RBF policy check (Forbidden no conflict, Mandatory exactly one
  distinct owner, Allowed permits conflict without a fee-rate
  constraint here), then original orphan insertion. No ordinary
  in-context mass/storage/standardness/fee check at this branch.
  Disabled orphan pool returns successful empty response without
  insertion; otherwise duplicate orphan, non-contextual orphan mass,
  conflicting orphan inputs, low-priority-first explicit iterator
  eviction and insertion. At all-high capacity failure, earlier low
  orphan evictions in the disposable projection remain, as original.
  No production random victim selection is claimed; supplied complete
  traversal is verified.
* Successful consensus result: contextual storage mass, strict input
  class and P2SH signature count, then original minimum relay fee
  (higher of compute/transient normalized mass; storage excluded).
  Strict relay and class checks are skipped with accept-nonstandard,
  not storage limits. Exact original conditional rejection ordering
  and fee minimum, including insufficient compute versus transient.
* Execute RBF **only after** the policy success gates, validate all
  conflicting owners before removing any, reject equal or lower
  f64 fee-rate and unavailable owner rate. Allowed and Mandatory
  handle original deduplicated owner input order; original result
  returns only first removed owner, even when multiple owners and
  descendants disappear.
* Main pool room selection works on the post-RBF candidate projection,
  protects high priority and candidate ancestry, scans the ascending
  ready frontier, then removes selected low-priority roots and all
  their main descendants, stops once enough space exists. The
  eviction statistic counts making-room removals only, not RBF.
  Original has a documented RBF-before-capacity partial-effect case:
  even when later insertion fails, earlier replacement removals
  remain in the original pool. This model exposes them in the
  **disposable logical projection**, while never changing prior
  actual archived or synthetic input model. We do not silently
  rewrite this behavior into an all-or-nothing original transaction.
* Main insertion returns the inserted ID and possibly replaced
  owner, updates main count/size, and declares dependent candidate
  outside independent ready frontier. Original post-validation does
  not itself remove a preexisting same-ID orphan on the success
  branch; the normal manager had already removed/released it before
  running this path. A direct synthetic success with old orphan
  deliberately still present demonstrates the original overlap
  behavior; it is a diagnostic output, **not a valid next public pool
  capability**. Prior real native accepted-parent promotion handles
  actual orphan removal before ready insertion.

Two public review points:

* `review_control_postflight` consumes prior sealed Control lifecycle,
  explicit bounded descriptors and explicit synthetic callback result,
  controls for input script class / P2SH counted sigops, mass/fee and
  policy. Up to 64 entries per group and 16 input/outpoint slots. This
  performs logical staging only; no new true signature is fabricated.
* `review_archived_postflight` takes real previously sealed historical
  PromotionSession and canonical original signed transaction bytes.
  Derives original candidate identity, actual accepted/main registry,
  genuine input membership/absence and contextual signature/amount,
  maturity and mass result under existing stronger archive validation.
  Strict original post-policy is then applied separately. No caller
  provided "consensus passed" switch in archived path. A locally
  ready producer output without root authentication is explicitly
  deferred/refused (AwaitingParentContext); not falsely marked as a
  genuine original full consensus validation result or ready spend.
  True absent source UTXO with no ready parent can be reviewed as a
  missing-outpoint/orphan outcome. Source remains an original
  public archival Custom450 fixture and never current sync. All
  earlier root/candidate state remains immutable.

## Independent compiled source and evidence

Original Rust methods compiled from exact pinned source: entire
post-validation routine, accepted/duplicate checks, context storage
and standardness/relay checks, original RBF constraint/execution
and owner rules, actual orphan insertion/removal/capacity/BFS,
original main room selector and actual original main insert/removal
methods (including ready relations). Only visibility adjustments
needed for isolated source context and two panic-only ID formatting
expressions adapt original hash Display to std fixture byte arrays.
The reference compiles local std fixture structs and explicit map
iteration/byte count/metadata. Input P2SH scanner's returned count is
a synthetic control value in the Rust reference; no general script
execution is asserted from that metadata. Original body methods
are not shipped as a runtime engine. Original consensus result is
controlled in the source method comparison, not an actual native
Rust live consensus. Actual Blood archived path independently uses
native cryptographic rooted validation. Fixture main-size proxy
for actual archive is explicitly canonical byte length with generous
bounds, not an observed Rust heap allocation count or observed
historical mempool traffic.

Original compiled Rust and independent Python agree in **43 cases
(33 controls, 10 genuine archived signed cases)**. Checked:
accepted and duplicate races even on erroneous/missing callback;
other error ordering; orphan forbidden/RBF count-only/disabled/
duplicate/mass/conflicting/high occupancy; partial orphan eviction;
strict storage/class/P2SH15/relay threshold precedence; RBF
Forbidden/equal/MissingRate/multi-owner failure before any removal;
successful cascading; first owner return; staged RBF removals
survive later main capacity failure; low-priority room cascade
early stop; protected high/parent; direct orphan/success edge.
Blood VM/native also compares separate eviction reasons, full
logical projected entry fields, frontier order, counts/bytes,
minimum fee, failed input/owner and original result IDs. Earlier
models' exact graph and state constraints reused; no production
orphan/thread locks or live storage write introduced.

Actual verified historical cases use original root688 DAA686 and
root691 DAA690, 1,158→1,164 authenticated UTXOs:

* Genuine original signed source687 at root688 validates actual
  fee1, compute1624/transient1056, storage1667 and normalized1667;
  original permissive postflight projects main insertion. Strict
  policy projects insufficient minimum fee162400 even with original
  verified signature. No real fee estimate or transfer.
* Source689 currently in fixture ready set is duplicate; at actual
  child691 it is one of actual accepted-cache source IDs, checked
  before callback. A mutated signature of genuine public source
  when not duplicate refuses other-error without projection insertion.
* Actual source694 parent output genuinely absent at root688:
  projected stored orphan, explicitly disallowed, or duplicate
  orphan on second call. If only locally ready parent exists, no
  authenticated output and separate review refuses
  AwaitingParentContext, no pending local-to-root authority.
* Original child691 own transaction is not an accepted source ID
  just by its own body: old root maturity198<200 causes error,
  new root maturity202 allows a real native signature+context
  verification and original main insertion projection.
* Source694 unchanged signed descendant becomes genuinely rooted
  after actual source689 acceptance at child691. Prior native
  verified actual orphan-promotion event removes old orphan before
  ready insertion; new native postflight run projects same source694
  as one ready signed candidate, exact fee2/mass2036, using a
  fresh child fixture where original prior orphan was absent.
  Original old root and orphan queue unchanged.

No current predecessor proof, current UTXO mutation, current
pool admission, private key generation, signing, funds, public
peers, network broadcast, live mining job or nonce search.
No new raw capture; only existing public original source evidence
and deterministic synthetic review controls.

## Reproduce

    python3 blood-port/cli-replay/fetch_public_corpus.py
    bash blood-port/archive-mempool-postflight/test.sh

Fresh exact original reference compilation:

    RERUN_RUST=1 RUSTC=/path/to/local/rustc bash blood-port/archive-mempool-postflight/test.sh

Blood0.0.22, LLVM/Clang19, Linux unshare, Python3, isolated original
Rust1.85.1 with let-chain compatibility. No previous modules modified
or native executables shipped. Exact source-stage pins and reference
receipts are included.

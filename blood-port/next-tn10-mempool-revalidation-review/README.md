# TN10 mempool revalidation review
Pinned Rust v2.3.0 commit 2607c4629fe3eddad4e957247c6955358fc96e04.
This implements the bounded orphan-ready **diagnostic** phase, not an
accepted transaction pool. The upstream manager gathers ready orphan
transactions in notification order; unzips mutable transactions and
priorities; uses an initially empty TransactionValidationBatchArgs map;
chunks by normalized noncontextual mass; zips validation results back by
position; and performs post-validation with Orphan::Forbidden and the
priority-inferred replacement policy. Only a returned actual accepted
transaction triggers another orphan-unblocking wave. No such result can
be produced here. The ready-transaction eviction/mining index is a separate
upstream service not implemented by this module.

## Evidence and provenance
- Genuine historical signed v0 child z (7fe6fb5d…62be) spends the exact
  outputs of archived x and y. Prior verified canonical bytes and original
  reconstructed protobuf records, not fresh public traffic.
- Hash, full witness, each exact producer output index/value/script and
  UNACCEPTED_DAA_SCORE marker verified against earlier opaque completed
  relay receipts. The marker is provisional, not accepted UTXO state.
- Exact pinned diagnostic scope (protocol, generation, source, lifecycle,
  orchestrator owner and sealed local genesis) on roster and every event,
  while distinct completed peer-owner receipts remain permitted within the
  same base. Order must match roster's recorded ready sequence; no ID sort
  or caller-supplied reordering.
- Prior immutable orphan source fc91a1…972f retained exactly.
  apply_orphan_provenance.py requires that SHA and stages a minimal
  deterministic scope/local/ready-order provenance overlay producing
  0158f24f30eba998d2dbe6e74770aa1df8c76af5911564c2b96871b0d7b3aad7.
  Prior five VM tests still pass under overlay. No changes to on-chain
  validity, pool/peer authority or historical frozen packages.
- Actual derived size 434, compute mass 3154, transient mass 1736,
  normalized noncontextual mass 3154 at pinned TN10 500000/1000000
  limits. Declared storage mass 631 and provisional input-output delta
  317600; never presented as validated contextual fee or storage.
- Bounds 128 diagnostic rows, 2 MiB canonical witness content. Full
  witness conflicts, stale generation/owner, missing/duplicate schedule,
  missing slots, source mismatch, incorrect marker, and invalid context
  fail closed. No signer or public peer.

## Replacement boundary
Post-validation checks already-accepted first, duplicate second, missing
outpoint (forbidden orphan reinsertion), other consensus failure, reported
context limits/standardness, then replacement constraints. Low/P2P
allows RBF, High/RPC forbids it. Strict f64 normalized rate comparisons
match the original method: equality fails, including integer distinctions
lost at IEEE-754 precision boundaries. Missing or zero denominator
reports fail closed (zero mass is outside this accepted diagnostic
subset). All reported owners must pass before even the hypothetical
boundary verdict; a partial pass never implies deletion. Conflict and
fee reports in these fixtures are synthetic arithmetic only: the
archived witnesses are not claimed to conflict, to have current pool
ownership or to be spendable. Actual removals, acceptance, next waves,
broadcast and synchronization all remain false. A boundary-pass verdict
does not model subsequent actual pool capacity, eviction/addition or
authenticated consensus/mempool state.

## Reproduction and results
vectors.py verifies exact upstream Git blobs and previous archival ledger,
compiles the original Rust chunk, mass normalized_max/normalized_transient,
calculated_feerate, RBF policy constraints/execute/validation and batch args
methods with explicitly typed local fixture stubs. Visibility-only
adaptation of pub(super) for standalone oracle. 29 chunk cases, 9
normalization pairs (including 2^53 and u64::MAX), 14 reported RBF cases
(including all-check-before-removal), empty args. Actual z mass/fee from
canonical independent archive parsing. No new live acquisition.
8/8 Blood VM pure, 9/9 optimized native including cross-generation and
owner exact-content rebind refusal; 3 expected private-literal compiler
refusals; original five VM orphan regressions passed under the overlay.
Check/lint zero. Stage contains 108 pinned source files.

Use BLOOD_RESTORED_PORT_ROOT to point at restored v19 blood-port; build
vectors.py with exact pinned reference and Rust 1.95.0 --write (omit
--write to verify existing vectors), stage.py with a unique empty
directory, then blood check/lint/test revalidation with Blood 0.0.22
offline. Native: --engine native --release --timeout 180;
VM: --engine vm -k pure --timeout 180. Copy forge-denial.blood.txt into
the staged revalidation package only for expected compiler rejection,
then remove it. Do not run a public peer, signer or wallet. The new
module is diagnostic, not a pooled transaction or sync authority.

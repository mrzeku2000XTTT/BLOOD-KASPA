# Current joint commit requirement (no current-state plan)

A tiny cap-free coordinator consumer of the already verified
`kaspa.import_retention.Review`. This package does not run an archival
replay, reopen a store, collect new proof, change a pointer, delete files,
or introduce another authority type. It reports the **first actual missing
prerequisite** for a proposed current joint state commit, binding that
assessment to the exact preserved archival generation and final78
observed current candidate evidence. No archived generation is a
current Testnet-10 processing baseline.

`joint_commit_prerequisite(retention: Review, current: Candidate,
intent: Intent) -> Result<Requirement,Error>` consumes the existing
sealed archival retention review. It calls that package's existing
`authorize_current_import` and requires the genuine
`MissingCurrentPredecessorAuthority` refusal. It additionally checks the
actual final78 candidate's full canonical claim pin and independently
pinned prior native compact readiness and pruning-predecessor receipt
identities. A same-source earlier 64-evidence candidate is not the exact
current generation. The independent source generator verifies the prior
actual native repeated cold-readiness result, exact source/generation/
catalogue/checkpoint/target/compact digest and point, all absent
current-authority flags, separate correctly configured genesis proof,
and actual typed pruning-predecessor refusal. The source-receipt status is
not a fresh native reopen or peer response. The new Blood package only
uses previously emitted verified receipt identities.

The intent must separately name the exact observed relay target,
declared remote pruning point and **relay's** declared UTXO root and
accepted sequence. The missing pruning-point header has no authenticated
root; the relay header commitment is not its commitment. Even an identical
caller-asserted pruning root is refused. An existing archive combined
pointer, an observed candidate generation, or even the known genesis ID
offered as the current durable baseline is refused; arbitrary asserted
current baseline digests are also refused. The actual authenticated
current baseline, pruning root and joint physical plan are all explicitly
absent (`None`).

The narrow commit requirement order is:

1. Independently authenticate an ordinary local processing predecessor
   with selected-tip status/work; the genuine local configured genesis
   proof alone does not supply this.
2. Genuine current challenger proof, adopted pruning history and finality.
3. Trusted DAA/PMT/GHOSTDAG, point/anticone body and authenticated header
   tail in independently staged consensus.
4. Authenticated exact pruning UTXO and SMT, including the pruning point's
   own transactions.
5. Actual validated relay accepted-past root, accepted sequence and
   selected-chain transition.
6. Independently authenticated same-network physical current old baseline.
7. A single actual durable generation binding state, selected map, body
   availability, accepted index and retained rollback references under a
   freshly rechecked old pointer and physical state. Archive-only KBDVCOM1
   receipt comparisons cannot authorize this future transition.

For actual prior final78 observation the upstream first refusal remains
`MissingLocalProof`, and native persistence refusal is
`UnadoptedPruning`; five missing direct IDs, forty-one higher IDs and
one missing pruning point are unchanged. The next actionable requirement
is ordinary local processing predecessor authority. The seven groups are
a prerequisite contract, not completed milestone estimates.

The pinned Rusty Kaspa v2.3.0 reference separates proof comparison with
already-running local processing consensus
(`consensus/src/processes/pruning_proof/validate.rs`), proof/trusted
sync (`protocol/flows/src/ibd/flow.rs`), exact pruning UTXO root and
point's own transaction validation, and virtual atomic batch
(`consensus/src/pipeline/virtual_processor/processor.rs`:
`import_pruning_point_utxo_set`, `commit_virtual_state`). The
additional current baseline/physical visibility fence is the Blood
staging safety requirement, not a claim of Rust physical DB compatibility.

`Requirement` is a public diagnostic, never a permit. There is no writer,
activation action or deletion function in this package. Nothing is
inferred from claimed booleans or receipt hashes beyond the prior
source-receipt identity and observed refusal.

## Reproduce

Run `BLOOD=/verified/blood ./test.sh NEW_SCRATCH` using Blood 0.0.22
and its working native compilation toolchain. Strict generation consumes
seven prior receipt/manifest inputs, verifies the prior retention package
files, and stages only five previous Blood files and five new Blood
files plus workspace manifest. VM/native tests construct real prior
sealed Review values through its public preflight (no private issuers)
for all three exact source-receipt archive generations, compare all three
independent requirement pins and verify refusal controls. No raw capture
or original physical store is read. Compiler denials confirm the public
diagnostic cannot mint an import permit or private retention Review, and
there is no current writer. The previously verified *actual physical*
stores and prior source releases remain unchanged.

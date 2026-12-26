# Unified bounded sync lifecycle: archival ready, current blocked

Small Blood-native **library-only** interface, no new CLI, network transport,
current engine, acquisition, state replay, store, RPC, or write authority.
The stage removes the earlier diagnostic executable entry; it reuses the
frozen `archive-scope7-provenance-api` opaque archival view. Fresh live
readiness remains the responsibility of the separate prior native
readiness CLI and its existing actual gates.

## API and exact state

In `kaspa.archive_dynamic`:

* `open_bounded_current_blocked(raw)` yields an opaque
  `BoundedCurrentBlocked` only for the exact independently published prior
  actual `tn10-unified-state-readiness/READINESS-VERIFICATION.json` SHA-256,
  length 26,704. The pure parser selects the actual 32-header profile and
  checks the repeated source/generation/catalogue/target/checkpoint binding,
  configured genesis review, fixed candidate-only evidence, and false
  authorization flags. This is a **recorded** diagnostic, not a fresh
  current-state query or a live consensus proof. It cannot accept arbitrary
  externally edited JSON. The source package's actual diagnostic reported:
  32 visible headers, 18 isolated bodies, 64 candidate evidence items,
  216 input references, one missing authenticated direct reference.
* `archival_ready_current_blocked(ColdArchiveProvenance,BoundedCurrentBlocked)`
  joins the two existing typed inputs into a sealed `SyncLifecycle`. The
  immutable archival view must be from scope 7, RecordedMixedArchive, revision
  1 or 2 and complete historical skip-PoW source. The current diagnostic is a
  distinct TN10 configured genesis / observed candidate-only source. It is
  not possible to substitute an archived point/root/peer source for current
  history. This function is pure: no replay, disk access, connection or
  mutation. The archive summary is an already-verified snapshot, so the
  caller must invoke the existing `recheck_scope7_provenance` before actually
  using it across another operation.
* `sync_lifecycle_report` exposes the named stage
  `archival_ready_current_blocked`, exact primary reason
  `MissingCurrentPredecessorAuthority`, exact pruning reason `MissingPoint`,
  and persistence reason `UnadoptedPruning`. The report pins all distinct
  archival/current provenance inputs in the private domain `KBDSLIF1`.
  It explicitly marks archive snapshot readiness, required pre-use
  revalidation, recorded current diagnostic, distinct scopes, and false
  current sync/authority/active-state-write flags.
* `sync_lifecycle_request_current` always returns
  `Err(MissingCurrentPredecessorAuthority)`; it yields no capability,
  transition, network permission, spendable state or current import.
  Public report fields alone cannot mint the sealed archive, current
  diagnostic or lifecycle type.

The authentic missing current predecessor and selected tip/chain history,
adopted pruning point, and associated trusted UTXO/SMT/state authority
remain external engineering evidence requirements. Neither the compiled
library nor the actual archived scope-7 state closes these gates.

## Verification

The compiler checks the actual typed API taking the pre-existing sealed
archive view. Native and VM pure unit tests use the exact known prior
published actual current diagnostic; the transient test-only source is
generated from that source SHA, with no additional published duplicate
record or raw captured traffic. Two pure projection cases reuse the exact
public fields of the already verified high (row 320) and inverse (row 211)
prior archive reports. They match independently derived lifecycle digests
in `FIXTURES.json`. These tests deliberately do not instantiate a new
`ColdArchiveProvenance`, rerun its original source replay, reopen stores or
claim a fresh invocation of its underlying native archive opener.
The prior `archive-scope7-provenance-api` package independently verified
that opaque opener and pre-use recheck against the actual native retained
high/inverse stores.

10/10 VM and native tests pass (four new pure declarations; six inherited).
Eight external compile-only probes reject sealed report access/mutation,
caller-supplied diagnostic/archival reports as authority, private
unpinned decode/projection, and blocked lifecycle as a current authority.
The pure projection tests refuse altered receipt content, wrong scope,
origin, claimed current authorization, and scope conflation. Lint completes
with inherited advisory messages only. No new stores, physical writes,
peers, current/archival replay, live sync or RPC were run for this package.

## Reproduce

Use pinned Blood 0.0.22, compatible verified native LLVM19 toolchain, Python
3, Linux. All inputs are exact previously frozen source-only packages and
public text diagnostics; no private observed capture or actual retained
store is needed for these pure tests.

```sh
BLOOD=/absolute/path/to/pinned/blood ./test.sh /new/private/scratch
```

The source stage, generated test fixtures and final package have independent
SHA-256 manifests. The original pinned current test's proof/receipt remains
in the existing package; this is only an explicit safe coordinator
condition awaiting missing authentic current-profile evidence.

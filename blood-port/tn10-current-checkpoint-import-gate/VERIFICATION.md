# Verified execution receipt

Pinned Blood **0.0.22**, native release executable, previously verified local clang19/native toolchain. Independent Python oracle recalculated original configured TN10 genesis capture/header bytes, exact checksummed physical/artifact image, both current source headers' keyed hashes and the typed per-review receipt hashes. Source-only stage assembled from the actual prior modules. No previous module was changed by this package.

## Actual checks

- Combined workspace `blood check`: **passed**.
- `blood lint gate` and `blood lint fixture`: **0 findings** each (after removal of a redundant read-borrow clone).
- `blood build kaspa.tn10_import_fixture.main --release`: **passed**.
- Two fresh native executable processes read the copied complete, genuinely persisted 24-source and 32-source finalized stores from the actual unified native pipeline fixtures. Both returned exact expected success text after rejecting all current import authority. No actual current state writes. Copy and original every-file SHA256 and file counts remained unchanged.
- `test.sh privacy`: an independently compiled external package attempting to construct `CurrentPersistencePlan{point:...,state_digest:...}` was rejected by `privacy_violation: priv struct literal`. The dependency typecheck and lints also passed before that denial.

Local configured genesis known state is empty (verified actual scoped proof, not a current proof):

| Item | Exact SHA256 |
|---|---|
| Configured genesis capture image | `365653d56d5e09e1c6596b531a46806d95abfe6006a945dae7923d978e7e5907` |
| Full-window scoped genesis proof | `296c8de068f95c44c816db490ef0cccd3341aea6dee73a4c8a8c5c35f6163a71` |
| Canonical review-only artifact `KBPPRN01` (211 bytes) | `cb1b324ce4230ae8449eba1f77936795ef041923fe18cdb7005a402b391787bd` |
| Existing empty physical image `KBP10DB!` (25 bytes) | `a983b92480e55513d7d37fd589f82d7360c99779f8b3981dd48b10295c2a67e3` |
| Typed local review `KBLCST01` | `9cc84c2966bd205c7ea59304efa98cc03a41653263eaa8f0a295ef064d8d3aab` |

Both native processes matched every independent local field, reopened the same local artifact, rejected an altered artifact and wrong independent genesis full-window proof pin, then checked the exact real durable current target. Both rejected treating genesis as current, guessed empty accepted-past UTXO state, substitution of the local genesis artifact for the unrelated declared pruning point, and any persistent import plan with unavailable authority. Both actual current targets return full-window `MissingCurrentPredecessorAuthority` and persistence `UnadoptedPruning`.

| Actual current source | 24 rows | 32 rows |
|---|---|---|
| Selected target original row | 23 | 31 |
| Durable candidate evidence | 49 | 64 (configured cap) |
| Target body isolated | yes | no |
| All isolated bodies | 6 | 18 |
| Actual input references | 150 | 216 |
| Final source recovery revision | 7 | 19 |
| Exact still-missing authenticated direct predecessor | `8921b1441f78465bfb500c5a9c189835b2474005f1257e188ca0170950368479` | `a1f52db09de02bb4052dd6a8baec41776e7a0dfc1d6c0fa3708d023973082bc6` |
| Original and copied data files untouched | 70 | 109 |
| Aggregate file-name+SHA256 digest | `1bf2174289b420454f1e7facfc7ccd10773853444c03dce8a5cc87e07021863d` | `9ced07095b97fdc02e3a3403b76a3e046d02c3e7b965fee1b999bafd0fa5cf64` |
| Typed current review `KBCIP001` | `d1f07f478ad99b2df2b6ca3e9c7051714b7eaab53ba7056cee5e45079222d81a` | `53fd8e2ff747c827ba21d01aac574e1a28b3fbafdccb40944fd21ee50b39a026` |

`oracle.json` provides full exact roots, sequence roots, source/catalog/checkpoint/target pins, and independent producer manifest hashes. Both current headers actually declare the same unrelated pruning point `640d362f902a8e47d751f41114261adf63347495ca829e9324a64de54d7177a5`, not present within either supplied current source set, and neither target's accepted past matches the empty local genesis root. Current predecessor status, activation history, processing pruning adoption, numeric DAA/median windows, trusted pruning UTXO state, accepted-past UTXO state, and durable current authority remain unverified. No writable plan exists. Neither real corpus supplies a matching non-genesis full state or pruning artifact, so content checks are **negative-only** on these actual current inputs; positive matching-content verification is not claimed. No VM execution was performed for this native integration; no live TN10 connection or database writes, no funding or signing, no production readiness.

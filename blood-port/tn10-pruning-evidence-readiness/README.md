# Pruning evidence readiness

Input-driven checklist for a supplied pruning-evidence record. It parses that record and hashes the supplied canonical header preimage with the existing `kaspa_header_parser` (`kaspa.header.parse_preimage` and `kaspa.hash.header_hash`). It does not copy the hasher, and it does not copy the unmerged public-projection or RPC-header packages.

The current predecessor contract already lives in `blood-port/current-pruning-recovery-prerequisite`. `authorize_current_import_prerequisite` always returns `MissingCurrentPredecessorAuthority`. `authorize_archive_discard_from_current_import` always returns `ArchiveScope`. Those functions also reopen an archival marker and need the prior recovery files. This package does not reopen that store and does not duplicate the archive selection. `request_current_import` uses the same two refusals: a field-complete testnet record still returns `MissingCurrentPredecessorAuthority`, and an archive-profile record returns `ArchiveScope`.

`current_adoption_allowed` is false. `current_import_allowed` and `archive_is_current` are written false on every report. `parents_inferred` is false and `higher_levels_added` is 0. A matching digest is not adoption.

## Record

`KPEV1|claimed=<64 hex>|profile=tn10|links=<direct count>|proof=<64 hex or ->|smt=<64 hex or ->|network=kaspa-testnet-10|authority=<64 hex or ->|header=<canonical preimage hex>|`

`profile=archive` requires `network=kaspa-custom450-archive`. Any other profile or network pair is `InvalidProfile`. The field scan stops at 9 starts. `-` is an absent proof, SMT root, or authority attestation, and the record is `Incomplete`. An authority attestation that differs from the supplied SMT root is `CommitmentMismatch`. `links` must equal the first parent-level count of the parsed header.

The 32-byte proof, SMT, and authority values in the tests are shape witnesses. They are not a pruning proof, an SMT inclusion proof, or an authority from a node.

## Captures

The one-level public point `640d362f…` recomputes `c40a62c0…`. The one-level parent `1d2aa58b…` recomputes `e6e444b9…`. Both are `HeaderMismatch`. Supplying the recomputed point id still fails closed, because the proof, SMT root, and authority attestation are absent. The 61-level control `395c91a2…` matches and still cannot be imported. The same header with `profile=archive` stays `ArchiveSeparate`.

No live peer was contacted. Canonical parent vectors for the point and parent remain absent.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

`python verify.py --emit`

`python verify.py --engine vm`

Native release needs the Visual C++ x64 environment and `BLOOD_CC`. Then:

`python verify.py --engine native`

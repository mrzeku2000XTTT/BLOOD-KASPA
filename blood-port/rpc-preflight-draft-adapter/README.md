# RPC preflight draft leaf

BK-GROK-022-R2. This package depends on `kaspa_rpc_transaction_admission` and `kaspa_mempool_validation`. The mempool package does not depend on it.

`review_draft_preflight` passes `canonical(Draft)` into `review_archive_preflight`. The session argument is the existing opaque `PromotionSession`. The return value is the existing `ArchivePreflight`. This file does not construct either value and does not set current admission.

The preflight ledger has 67 files. `workspace.blood` in that ledger is `7ef71e75b178ff8a8975d7e3e475adebc639614d73b47879845a5bed302be101`. `PROSPECTIVE-WORKSPACE.blood` replaces that member list with the same 19 directories plus `rpc` and `leaf`. The four RPC sources and the two leaf files are new paths. `PROSPECTIVE-STAGE-SHA256.txt` has 73 paths. The other 66 preflight files stay at their ledger hashes. `stage.py` was not run.

The three shared mempool files match the RPC closure and the preflight ledger. The preflight `mempool` directory also contains `preflight.blood` and `promotion.blood`, so that directory is the superset a later stage would compile. This package does not copy those files.

`from_canonical([])` is the only named test. It stops in the Draft parser. No test builds a `PromotionSession`, because its fields are private and this leaf does not call `open_promotion`. The archive diagnostic call is therefore unrun. No compiler command is claimed.

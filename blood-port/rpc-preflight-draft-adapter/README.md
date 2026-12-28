# RPC draft preflight adapter

BK-GROK-022-R1 source proposal. The three files in the RPC mempool closure are byte-identical to `mempool/package.blood`, `mempool/mempool.blood`, and `mempool/policy.blood` in the committed preflight stage ledger. The preflight ledger also contains `preflight.blood` and `promotion.blood`. That is a superset, not a changed copy of the shared files.

`bridge.blood` is proposed as one extra file in that superset. `review_draft_preflight` passes `canonical(Draft)` into `review_archive_preflight`. The session argument is the existing opaque `PromotionSession`. The return value is the existing `ArchivePreflight`. This file does not read private fields and does not set current admission.

The canonical three-file package cannot see `review_archive_preflight`, so this file is not a dependency of that package. `rpc-transaction-admission/test.sh` and the old sources were not edited. `stage.py` was not run. No compiler, VM, or native command is claimed. A session was not minted, so no test body was invented.

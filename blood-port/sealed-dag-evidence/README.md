# Sealed selected-path evidence

BK-GROK-019-R2, source only. This package is an immutable snapshot diagnostic. It is not active freshness. `project_immutable_snapshot_dag` reads `get_chain_state` on the session it was given. A later sibling commit is invisible to that snapshot, so an old session and its old pin still match. That is not a stale-sibling proof.

The check that would see the transition is private `indexed_guard` before and after `indexed_chain` in Bob draft PR 182, head `b461b19b9febc04128c9b36da6df72129b669954`, packet manifest `8fa4d41ae534a4ea91dd0d8c0c917bb13ba2a3eae2b20be453783d5a93727b4f`, file `blood-port/qualified-archive-lease-rpc-source63/indexed-query/overlay/qualified-index/lease_indexed_query.blood`. Those functions are not public, not copied, and not edited.

`refuse_unowned_dag` returns missing evidence for recomputed pin and digest, a wrong genesis, a wrong anchor, an id whose length is not 32, and a count above `kaspa.archiveindex.LAST+1`. The count is checked before any id is cloned. Committed `archive-persistent-chain-index` has `LAST` 221, so this cap is 222 ids. `receipt-qualified-persistent-index/stage.py` rewrites a staged copy from 221 to 222. This package does not run that stage, so the 223-id row is not visible here.

Mergeset and antipast queries on the snapshot return missing evidence. `current_authority` is false. This is not GetBlocks and not `qblocks`. Named source tests do not open a sealed archive and do not run the private lease. No compiler, VM, or native run is claimed.

# Native archive-watch-reconcile command

The previous SDK-style notification reducer, finite archive bridge, order-ambiguity guard and scan-consistency guard are now invoked by the real Blood read-only wallet CLI. The command uses the established authenticated persisted archive reader; it does not introduce a new database, root issuer, mock CLI or network.

## Native command and guarantees

    archive-watch-reconcile <before-prefix> <4996|5000> <after-prefix> <4996|5000> <devnet-address> [more addresses]

Both archive prefixes must already contain exact active historical rows. The CLI independently verifies the two existing persisted active manifests, all referenced archive objects, original roots, block IDs and counts through its existing reader. It computes watched-row differences internally; the caller cannot inject outpoints, amounts, event lists, DAA scores or submitted transaction information. The earlier archive-watch-events command and the new command share exactly the same validated event projection and per-address/global reconciliation helper. The new command is bounded to at most 128 changed outpoints; wallet balance and ownership remain historical diagnostics only.

After deriving the exact authenticated historical projection, the CLI invokes the prior Blood notification-order guard. It reports both DAA-first and UTXO-first trials, their full diagnostic balance totals and typed event counts, whether the final states agree, whether their traces agree, and whether either matches the complete target snapshot. It explicitly labels orderEvidence as UnknownEndpointOnly: the endpoint snapshots contain no evidence of actual original arrival order. It then invokes the prior scan-consistency guard on each successful trial for two controlled response cases: exact target changed-outpoint rows at target DAA (fresh), and old changed-outpoint rows at old DAA (stale). No network request, notification sequence, scan execution, state mutation or event emission is fabricated.

A convergent affected model is returned only if both schedules reach the exact historical target and both fresh-scan checks match. Otherwise it remains null with requiresResnapshot true. The separately computed explicitTargetSubsetDiagnostic only demonstrates the verified target subset; explicitResnapshotApplied is always false. Persistent writes, current authority, ownership verification, live balance availability and actual notification order are always false.

## Real cold CLI results

On row 4996→5000, both notification schedules reconcile exact historical balances. Their final state agrees, but their traces differ. Fresh scans repeat nine known target outpoints without insertion or discovery; stale before-row scans would resurrect two old mature outputs, so the stale scan check refuses. The historical diagnostic convergent model is available (five pending/four stasis affected rows), without adopting any live state.

On reverse row 5000→4996, both schedules converge to the same stale stored classification (three pending buckets which the earlier verified snapshot classifies as stasis). A fresh target scan cannot repair these buckets by merely inserting vacancies and ignoring duplicate keys; stale before-row scans would insert six wrong outputs. The command reports ConvergentSnapshotMismatch, requiresResnapshot true, and no convergent affected model, even though the explicit verified target subset diagnostic can be computed. No data is rewritten.

Tests also check same-root queries, absent watches, deterministic repeated runs, watch order independence, exact prior archive-watch-events output, archive-balance behavior, the existing current node's unsynced-balance refusal, wrong/missing/corrupted archive rows, duplicate and cross-network watches, and rejection of unsupported current-reconcile/sign/broadcast commands. Every actual CLI invocation is a separate native cold process. The exact previously provisioned synthetic/public historical files and unsynced local node files are hashed before and after every process; corruption is tested only using a throwaway copy of a manifest, not by changing the retained fixture. No fixture writer is linked into the production command.

## Source and test reproduction

This source-only overlay consumes the previously verified wallet-watch-events staged workspace (derived from BLOOD-KASPA e92799b88f240d2413a6d310ac3ae37d7d09b0a5 and pinned Rusty Kaspa v2.3.0 2607c4629fe3eddad4e957247c6955358fc96e04). stage-pins.json fixes all 164 prior staged Blood source files and 63 workspace package names. The script additionally checks exact SHA256 of seven previously verified notification reducer, historical bridge, ordering and scan source files. It copies only these source files into a new compiler workspace; the previous stage is not changed. The reducer/bridge manifests link the CLI's existing full wallet-readonly-context package (same pinned classifier) rather than a second copy of its namespace.

Required environment variables:
- BLOOD: absolute Blood 0.0.22 compiler executable, with matching native compiler/runtime.
- EVENT_STAGE: retained previously verified native wallet-watch-events source workspace. If starting from the exact pinned local checkouts, recreate this first using the earlier wallet-watch-events source package's integrated-test.sh. Use its retained staged workspace after the test-only provisioner is removed and prior production entry restored. This new overlay itself never builds a node or creates a historical store.
- REDUCER_SOURCE, BRIDGE_SOURCE, ORDER_SOURCE, SCAN_SOURCE: exact source directories of the previously verified wallet-notification-reducer, wallet-archive-notification-bridge, wallet-notification-order-guard and wallet-scan-consistency packages.
- OLD_PREFIX, NEW_PREFIX: the already existing genuine row4996 and row5000 persisted archive prefixes from the prior wallet-watch-events cold integration run.
- TN10_PREFIX: already existing verified unsynced testnet node prefix from the previous wallet CLI tests.
- WALLET_MANIFEST: prior wallet-readonly-cli fixture-manifest.json, SHA256 935566eaf4f34b56b3e017b1e16253bab4defc95c60a992843288141b236a625.
- EVENT_RECEIPT: prior wallet-watch-events verification.json, SHA256 b43d9c814af79e1844677aed4868bd5ec24c942bec1ac47a1854c101ca17b978.

Run ./test.sh. It creates a fresh isolated source workspace and compiler database, checks/lints the wallet CLI, runs both unit-test engines, builds only the actual augmented wallet executable, then exercises the existing cold file prefixes and runs compile-only privacy probes. No new full corpus materialization/copy, full node build, store creation, keys, funds, signing, broadcast, external peers or GitHub writes. Original SDK behavior was source-derived and tested through the pinned Blood implementations; no full Rust SDK execution or current-network claim.

The included cold-source-sha256.txt records the exact 165 cold fixture files used by these checks, with archive/ and tn10/ relative labels. The complete test script was rerun from a fresh staged copy after the first successful development run; integration.log records that fresh build, both unit-test engines, all actual native subprocess results and privacy refusals.

# Archive event projection to typed wallet notification reducer

A small offline adapter reconciling the previously verified finite archive-watch-events output with the separate SDK-style stateful notification reducer. It uses only the 11 changed outpoints from real archive rows 4996 and 5000. It does not place the full 6,816/6,820-row wallet in the bounded model or infer current account authority.

## What is validated

1. The fixture generator checks the exact SHA256 of the already-materialized original archive receipt and the independently verified historical event receipt. It derives all changed outpoints, maturity classifications, full balance totals, and ordering directly from the original rows and checks every field against the previous event receipt. It writes a compact fixture of just the changed outpoints and their original full records; both directions are checked. It does not copy or rematerialize the full corpus.
2. The Blood adapter validates event shapes, unique full outpoints, same immutable output identity for common metadata/maturity changes, and both sides' maturity with the original shared Blood classifier. It independently sums the affected subset and checks that subtracting its old contribution and adding its new contribution to the complete prior recorded balance gives the complete target recorded balance.
3. An explicit schedule advances the DAA first, then applies the notification removals/additions/updates to the old affected subset. This is an isolated proposed schedule, **not a claim about the actual original network event ordering**. Common metadata updates preserve their original bucket; maturity-only projection records are handled by the DAA event, not mistaken for additional credits.
4. Replay accepts only a source or target affected roster with the exact side's DAA, full immutable identity and metadata; extra or missing outpoints are refused. A stored bucket may disagree with the instantaneous snapshot classifier, intentionally retaining the SDK semantics. A repeated identical forward notification yields no additional transitions/credits.
5. A separate explicitly called resnapshot function rebuilds the affected subset from the target projection records after checking the full recorded balance delta. It is never an implicit fallback in audit or replay.

## Concrete real result

The archive moves from row 4996 / DAA 4994 (6,816 complete UTXOs) to row 5000 / DAA 4996 (6,820). The compact model only holds the five before and nine after affected records. Forward produces exactly three stasis→pending revivals, two removals and six additions; all recorded full balance totals reconcile, including counts and separately diagnostic stasis value. Replay yields eight ignored already-applied/missing notifications, zero new transitions.

Reverse notification replay keeps the three now-pending buckets when DAA decreases. It therefore intentionally *does not* match the exact earlier snapshot classification. The complete diagnostically projected pending amount exceeds that prior snapshot by 132,000,000,003 sompi and its stasis value is lower by the same amount, with three counts shifted between those buckets. The explicit target-resnapshot step restores the earlier affected roster to two mature and three stasis records; forward replay once more matches the later result. A synthetic common metadata change demonstrates the same distinction (stored Confirmed versus snapshot Pending), and a synthetic direct stasis→confirmed jump requests resnapshot rather than claiming normal reducer parity.

This is exact changed-subset/aggregate reconciliation against already authenticated *historical* receipts, not a complete root reconstruction, actual network subscription, live wallet, or spending authority. The adapter itself cannot authenticate a caller-supplied projection; source fixture pins and original verified archive reader provide that evidence outside the pure adapter. All authority flags remain false.

## Reproduce

Set these environment variables to existing local paths:
- NODE_CHECKOUT and RUST_CHECKOUT: Git checkouts containing pinned e92799b88f240d2413a6d310ac3ae37d7d09b0a5 and Rusty Kaspa v2.3.0 2607c4629fe3eddad4e957247c6955358fc96e04.
- REDUCER_SOURCE: exact previously verified wallet-notification-reducer package source (checksum locked).
- ARCHIVE_RECEIPT: the already-existing original materialized source-receipt.json containing original archived rows 4996/5000, SHA256 67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53.
- EVENT_RECEIPT: existing verified wallet-watch-events verification.json, SHA256 b43d9c814af79e1844677aed4868bd5ec24c942bec1ac47a1854c101ca17b978.
- BLOOD: absolute Blood 0.0.22 executable with native toolchain and runtime available.

Run ./test.sh. It independently regenerates/checks the compact fixture from the pinned receipts, stages the tiny previously verified reducer plus the bridge in a fresh temporary compiler workspace, checks file pins, runs compiler/lint, then VM and native-release bridge tests. It never copies the whole corpus or builds a node. No external network, real wallet, funds, signing, keys, broadcasts or GitHub writes are performed.

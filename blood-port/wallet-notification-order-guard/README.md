# Historical watch notifications: explicit DAA versus UTXO ordering guard

A small source-pinned extension to the already verified archive-notification bridge and stateful notification reducer. It audits a missing piece of event evidence: the exact arrival order of the virtual-DAA update versus the UTXO-change notification. It does not create a live wallet or subscription, modify the previous modules, or claim archived data provides live authority.

## Source behavior and guard

Rusty Kaspa v2.3.0 serializes notification handling under a notification write guard and dispatches VirtualDaaScoreChanged or UtxosChanged in the observed arrival order. Common remove/add events update the existing UTXO record without reclassifying its maturity bucket; the DAA path later promotes/revives the stored categories. Therefore an endpoint-only archive projection cannot safely invent an arrival order when the UTXO's accepting DAA changes near a maturity threshold.

This extension executes both endpoint-consistent schedules from the same pinned before subset using the prior reducer and bridge:
1. DAA change, then ordinary/common UTXO notification.
2. Ordinary/common UTXO notification, then DAA change.

Each trial returns the actual final tracked state, exact reconstructed full balance totals, classifier discrepancy count, typed phase/key/bucket/accepting-DAA trace, or explicit refusal. It compares tracked records plus maturity buckets and all counts/values, separately compares the event traces, and classifies the outcomes:

- BothExact: both successfully reach the exact final snapshot state. A diagnostic final state is available, but the actual event trace may still be unknown.
- ConvergentSnapshotMismatch: both converge to the same stored state, but it differs from the verified snapshot classification. Require explicit resnapshot; no state is silently chosen.
- OrderDependent: final stored states differ. The caller needs real notification ordering evidence or a verified resnapshot.
- OneRefused / BothRefused: at least one schedule failed, so there is no safe order-independent choice. The successful schedule is never silently substituted.

The local common_exact_result gate exposes only a convergent exact diagnostic state; it refuses the other cases. It does not return an invented canonical notification trace. All current authority flags remain false. Inputs still pass the previous adapter's strict validation of changed outpoint identity, old/new maturity, and exact full historical balance delta.

## Demonstrated with genuine archived and synthetic cases

From the exact prior 11-outpoint row4996→5000 fixture:
- Both orders reconstruct the exact same final wallet balances. The DAA-first trace starts with three revivals; the UTXO-first trace starts with removals. Both reach the same state, but event order cannot be claimed from these endpoints.
- Reverse both orders converge with three stale pending buckets, rather than the earlier snapshot's three stasis buckets. The full diagnostic pending amount is higher by 132,000,000,003 sompi and stasis lower by that amount. The gate refuses until an explicit resnapshot.

Synthetic real-rule boundaries:
- Old accepting DAA 145 at current DAA150 is pending. If current DAA155 arrives first the row promotes, then an accepting-DAA change to 152 preserves Confirmed. If metadata arrives first, the newer accepting score leaves the row Pending at DAA155. One ordering matches the snapshot and the other does not; the gate refuses to choose either.
- A stasis row with old accepting DAA100 and updated score160 at target DAA200 raises the previous reducer's direct-stasis-jump refusal in DAA-first order. Metadata-first can remain stasis. The gate records OneRefused and refuses automatic substitution.
- Both direct-stasis-jump schedules refuse; invalid endpoint balances stay invalid rather than being treated as a schedule choice.

## Verification and scope

Pinned original: Rusty Kaspa v2.3.0 2607c4629fe3eddad4e957247c6955358fc96e04, BLOOD-KASPA e92799b88f240d2413a6d310ac3ae37d7d09b0a5. Relevant upstream source: [serialized notification dispatch](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/wallet/core/src/utxo/processor.rs#L637-L650), [pending/stasis advancement](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/wallet/core/src/utxo/processor.rs#L263-L332), [bucket-preserving metadata update](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/wallet/core/src/utxo/context.rs#L328-L349). Expected tests derive from the pinned source and the already verified historical receipt; Rust SDK itself is not executed and no actual network ordering is asserted from the archive.

Set BLOOD (absolute Blood 0.0.22 with native compiler/runtime), NODE_CHECKOUT, RUST_CHECKOUT, REDUCER_SOURCE (previous exact wallet-notification-reducer source), BRIDGE_SOURCE (previous exact wallet-archive-notification-bridge source), ARCHIVE_RECEIPT (existing original materialized source-receipt.json SHA256 67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53), and EVENT_RECEIPT (existing wallet-watch-events verification.json SHA256 b43d9c814af79e1844677aed4868bd5ec24c942bec1ac47a1854c101ca17b978). Run ./test.sh. The script checks original/dependency pins, verifies the previous 11-outpoint fixture directly from the existing receipt files, stages only small source packages and this overlay, then runs check/lint and both unit-test engines. No full corpus is copied or produced, no full node is built, and no network/real wallet/keys/funds/signing/broadcast or repository writes occur.

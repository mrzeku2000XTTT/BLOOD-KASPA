# Blood watch-only UTXO notification projection

Adds an actual `archive-watch-events` command to the pinned read-only wallet CLI, using two existing archived checkpoints. This is a finite, authenticated historical account-notification projection, not a live subscription. It is deliberately separate from the unsigned planner and does not change transaction generation or storage.

## Semantics

* The existing `bind_archive` validation is refactored into a single private `verify_archive` helper and reused, rather than adding a parallel root/UTXO acceptance path. The CLI independently reopens each requested persisted active manifest, verifies every corresponding archive object and original block/root/count, restores the indexed rows, and rebinds them to the pinned historical fixture. The caller cannot supply arbitrary event records, state roots, balances, or private credentials.
* Addresses are canonical validated Devnet watches; neither ownership nor availability of current funds is asserted. Matching is by exact output script. As in upstream `UtxoProcessor::handle_utxo_changed`, outpoints no longer present are removed, new ones are added, and same-outpoint metadata changes are separated rather than emitting an independent double removal/addition. Unchanged outpoint payload must match; an accepting DAA change is a metadata update. The SDK's original maturity classifier is reused, so unchanged rows crossing stasis/pending/confirmed boundaries produce separate maturity events.
* Forward and reverse snapshot differences are deterministic by full transaction ID and little-endian output index, with ordinary removes then adds then metadata/maturity changes. Reverse projection recomputes the classification from the earlier complete root; it is not claimed to reproduce all original asynchronous reversal behavior. It does not manufacture intermediate notifications between snapshots, perform outgoing acceptance, or implement the wallet event bus.
* A second independent check reconciles the old count and value in all three maturity categories with the new balance by applying exactly the displayed events. This also occurs for each requested watch address. The existing SDK-style snapshot and display functions provide both balances. More than 1,024 events, invalid rows, duplicate watches/outpoints, future accepting DAA, malformed/changed state or failed reconciliation refuse; there is no partial or mutating result.

## Real example

```
archive-watch-events <before-prefix> <4996|5000> <after-prefix> <4996|5000> <devnet-address> [more addresses]
```

Both prefixes must already contain their respective verified original archive state. The established CLI exposes each supported row's complete pinned state; one separate old prefix and one new prefix permit testing both directions. Comparing real row 4996 (6,816 UTXOs, DAA 4994) with row 5000 (6,820 UTXOs, DAA 4996) yields two removes, six adds, and three in-place coinbase maturity transitions from stasis to pending. Reverse produces six removes, two adds and three reclassifications back to stasis. Same-root and absent-address views produce no events. Output includes both exact roots, DAA scores, historical balances, all affected outpoints, and explicit false `currentAuthority`, `ownershipVerified`, and `liveSubscription`.

## Pinned source and verification

BLOOD-KASPA baseline: `e92799b88f240d2413a6d310ac3ae37d7d09b0a5`. Rusty Kaspa v2.3.0: `2607c4629fe3eddad4e957247c6955358fc96e04`. Relevant original source: [context notification grouping/removes/adds/updates](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/wallet/core/src/utxo/processor.rs#L393-L484), [DAA/maturity handling](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/wallet/core/src/utxo/processor.rs#L263-L332), [metadata updates](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/wallet/core/src/utxo/context.rs#L551-L575). Expected historical output derives independently from the exact pinned original archive receipt and SDK thresholds. Rusty Kaspa itself was not executed.

Use local checkouts and toolchain with `NODE_CHECKOUT`, `RUST_CHECKOUT`, and absolute `BLOOD` set (Blood 0.0.22 with compiler, runtime, linker). Run:

```
python3 check-reference.py "$NODE_CHECKOUT" "$RUST_CHECKOUT"
./integrated-test.sh
```

The source-only overlay modifies only a private temp staging tree and compiler database. VM/native pure tests cover metadata update, maturity, exact reconciliation, duplicate or changed payload refusal. Native CLI testing reuses the existing wallet/node regression suite and two independently persisted public archive fixtures, each reopened by the real production CLI. No original repository or user files are changed. No network, keys, signing, custody, transaction broadcast or current notification stream is tested or enabled.

The final ownership-copy fix was applied to the isolated staged source and its exact checked-in overlay, then the same staged check, lint, both test engines, production build, independent fixture provisioner, and both full CLI suites were rerun. The staging log records the earlier compiler diagnostic; the integration log records successful verification. The single supplied integration script now includes all fixes and reproduces that staged source from the pinned checkouts.

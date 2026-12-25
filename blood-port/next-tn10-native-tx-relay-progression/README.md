# Native Testnet 10 transaction relay observation and request ownership

This bounded native Blood milestone uses independently verified prior
receipt modules in the **same native node executable**. It is not current
mempool acceptance, broadcast, transaction signing, or independent Kaspa
sync. The target remains a complete independent Blood implementation of
Kaspa under its unchanged protocol. Reference pinned Rusty Kaspa v2.3.0,
2607c4629fe3eddad4e957247c6955358fc96e04; compiler Blood 0.0.22.

## Actual official reference diagnostic

`--offline-acquire PREFIX ROSTER SHA loopback-tx-notfound-diagnostic LOOKAHEAD_PIN PORT --genesis-diagnostic-only`

Only explicit literal 127.0.0.1 and previously verified same-stream known
genesis header/body/relay reads, followed by exact blank-route field12
request of the fixed genuine configured TN10 genesis transaction ID.
Actual official field21 NotFound response, not proof of actual absence.
An explicitly labelled synthetic **unsent** INV15 binds the diagnostic
request lifecycle; no unsolicited inventory or actual relay transaction
observed. The actual reference was isolated with no external routes.
Real monotonic timestamps and exact owner1/token1 release of this one
reported response. Re-examine sealed actual local generation, source,
catalog, lifecycle and current candidate before and after the transfer.
No new public-transport methods and no current-state writes.

## Reconstructed archive evidence and receipt retention

`--offline-acquire PREFIX ROSTER SHA offline-tx-relay-review LOOKAHEAD_PIN OWNER BUNDLE SHA [retain|recover PATH --diagnostic-pair-only]`

Bundle KBNTXR01 (8 bytes), little-endian u16 record count 3..18, then each
record u8 direction (1 incoming,0 outgoing), u32 LE length and exact
protobuf bytes. Total file cap 2 MiB. Positive unique decimal u64 owner,
protocol11. Exact Inv15 incoming and Request12 outgoing, followed by
1..16 ordered blank-route Tx3 / TransactionNotFound21 responses. Declared
diagnostic clock: inv0, plan1, request2, response3..N, finish N+1. Actual
archived canonical wire re-encoded from original source, not live.
Found must match an actual sealed current-view isolated source record:
exact full canonical bytes, ID/full hash, exact source block header,
fixed declared PoW and body commitment/isolated digest/ordinal. No
acceptance inherited from archive or peer claims; NotFound only a report.
Ordinary signed v0 historical witness bytes and structural v1 coinbase
only; archive contains no signed v1, no signature validity/admission
claim. A copied altered v0 signature witness with unchanged ID but changed
full hash is refused rather than confused with the original.

Actual native opaque lifecycle tracks exact ordered request ID scope,
reported-only nearly-synced policy, rejects not-nearly-synced and
caller-supplied in-flight claims, wrong owner and same-owner busy.
At strict >1000ms retry successor may claim; old disconnect cannot release
successor token; completed response releases only matching owner/token.
Local read expiry at exactly 120000ms after last action; before boundary
refuses, after expiry terminal. These extra runs are deterministic local
diagnostic controls, not actual network dispatch.

Same source/generation and owner bind exact complete transaction
observations into separate receipt retention. Diagnostic plan begin10,
stage100, duplicate atomic refusal, premature expiry120099 refusal,
expire120100. Optional retain/recover requires explicit separate existing
private temporary directory under /tmp/blood-tx-relay-<safe> with exact
path checks; no symlink root, no node prefix. Physical diagnostic
snapshot/WAL created only by explicit retain, actually reopened in cold
separate process; exact altered/cross-generation/cross-owner pair
refusals. Never actual mempool or current authority. Without retain,
no disk write. No current node state mutations in any mode.

# Configured Blood-native historical DAA/idle service integration — verified41

Additive source-and-evidence release. This preserves the already verified #146 configured DAA source and every prior archival owner. The overlay changes three files of the exact 475-file DAA successor stage (dual/entry.blood, dual/state.blood and dual/state_tests.blood). A fourth file, dual/timing_native_tests.blood, is added only to the separate 476-file native test stage. The original DAA parser/manifest, historical archive, other 472 stage files, and canonical source directories remain unchanged. No direct replacement of canonical owner files and no new current admission authority.

## Actual acceptance, not planned results

Exact configured41 isolated run (one release attempt; exit 0) on tested main 12ebaa227fa748b1707a8ee31d8bc90e9ebab33c. All 15 monitored lanes passed: four compiler checks, four zero-lint runs, eight pure VM tests, nine native tests and one fresh native release. Same read-only binary: 4,275,952 bytes, SHA-256 f8c883e02b0ac83aaaa778b2362386f0c9c2cc9948ec9a3986ec15db13bbcedb.

The actual local-only service and refusal checks on that binary:
- Seven configured runs (five baseline with 65 fixed replies; two pre-peer with 26 active fixed replies), 12 separate preflight/refusal controls, occupied listener cleanup, real SIGKILL and explicit recovery.
- Eight distinct missing-method cases across both versions, pre-peer/active, and zero/nonzero request IDs. Each returns gRPC status3 exactly once, zero bytes and zero decoded response messages, preserves two slots and matched Pong, clean lifecycle. 52 subsequent fixed replies on the four pre-peer cases and four active post-empty roster controls.
- Two **cooperative timing refusal** cases with observed server SETTINGS, zero queued peer protocol bytes and clean stop. Not successful peer transfers or a preemptive hard deadline.
- Eighteen DAA-specific local services, 26 exact active replies, 2 pre-peer refusals, 16 malformed active refusals and 16 post-empty roster controls. No third RPC slot.

Hard 700 MiB cap / stop at 660 MiB; observed peak 447,860,736 bytes. Fresh source and tool/fixture pins, same binary, read-only originals, final cap/isolation/resource guards and both copies' non-lifecycle bytes all verified. All 73 original fixture source and 10 auxiliary hashes preserved. Raw private ephemeral fixture data, raw private receipts, local paths and executable not published. FINAL-RECEIPT.json is the exact sanitized runner result. PASS-SUMMARY.json is independent extraction and post-exit integrity confirmation.

## Reproduction boundaries

COMPOSED-PURE-SHA256.txt and COMPOSED-NATIVE-SHA256.txt are exact complete stage ledgers (475 and 476 files). The source map derives from the previously verified 475-file DAA stage and exact retained prior source/evidence/helper pins. Three source edits are frozen in overlay/dual, and the native-only test is frozen separately. Evidence39 carries the exact strict verifier and patch; runner41 and review41 preserve the reviewed guard changes and source-only guard diagnostics. The runner is a source-bound historical reproduction recipe requiring the pinned preceding packages/toolchain/fixtures and separately qualified fresh isolated environment, not a standalone public node launcher. It may not be invoked otherwise. Published source overlay remains separate from previous immutable fixtures/owners.

All traffic was local loopback. Current adoption false, active current UTXO false, public synchronization not claimed, no funds or live database accessed.

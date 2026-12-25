# Native TN10 archived transaction dependency revalidation / peer request ownership

A bounded native Blood command (same native node as previous proof,
header, body, relay and transaction diagnostics), not an actual current
mempool, authenticated current UTXOs, a transaction broadcaster, or a
synced node. Pinned official Rusty Kaspa v2.3.0
2607c4629fe3eddad4e957247c6955358fc96e04; Blood 0.0.22.

`--offline-acquire PREFIX ROSTER SHA offline-tx-mempool-review LOOKAHEAD_PIN OWNER_A OWNER_B ARCHIVE_FILE SHA BUNDLE SHA [retain|recover PATH --diagnostic-pair-only]`

All CLI data and transcript clocks declared diagnostics, explicitly
reported status/outcomes solely for reference-flow boundaries. No network
effects. Fresh exact persisted local View opened before each operation;
generation/source/catalog/lifecycle/genesis/candidate rechecked.
Strict distinct nonzero decimal u64 owner, local reported handle not
authenticated peer identity.

## Exact archive content

An explicit external historical file KBNMPAR1, exact 31,502 bytes, SHA
3d846695437171c8d295d356b7a6ecc053344804fa7dd967dfd409e703f004d1.
Independent source receipt from exact original body archive pin
14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801.
Four records with original row number u16, header ID32, u32 wire bytes
length, exact reconstructed full field13/route23 protobuf envelope,
rows 21,37,62,65. Fresh native strict decode verifies full canonical
header ID, fixed declared target PoW, full body Merkle root and body
digest. Only exact signed ordinary v0 transaction witness bytes within
the pinned historical archive are eligible as Found observation.
Original signed bytes present, not a signature-validation or current
admission statement. Any other actual or modified witness (even same
v0 ID but changed full hash) refused. Archive rows outside active24
cannot grant scope/current history, proofs, acceptance or actual fee.
The separate authenticated historical Custom450 devnet context proof
is not an authority issuer for this TN10 diagnostic.

## Local owner journal and separate paired diagnostic checkpoint

Declared replay first owner inv0 plan1 req2 responses3..N finish N+1;
second owner same chronology offset50, token2. Actual prior opaque
request registry and typed durable request lifecycle both run each
operation; exact contents and token matched, each Finish links actual
private retention Plan from begin0 to finish-time stage. Cap combined
24 lifecycle events including two claim and two finish, max16 responses
per nested bundle. Each completion returns exact owner-specific
retention state. Compare first NotFound IDs against second observation,
link exact two lifecycle events, owner/token/window and retained
transcripts. Same diagnostic lifecycle linked is not same live
network registry/peer identity. Separate optional bounded private
paired diagnostic snapshot/WAL one outer marker; retain in a fresh
existing explicitly named /tmp/blood-tx-peer-diagnostic directory with
valid prefix and root lstat, never node directory. Cold recover must
derive same scoped owner proof, input and exact physical pair.
No actual dual-store atomic commit, request dispatch or mempool mutation.

## Input bundle

KBNMPR01 magic8, two u32 LE length-prefixed KBNTXR01 exact nested
transaction bundles (first then second), u16 candidate count 1..8,
each candidate ID32 + priority u8 (0 LowP2P,1 HighRpc), u16 producer
count1..16 + producer IDs32, u16 outcome count1..8, each candidate
ID32 + five bool bytes [validation_passed,missing_outpoint,
already_accepted,already_in_pool,context_checks_passed], optional
incoming rate u8 presence then fee/mass u64 LE each, u16 conflict
count≤8, each conflict owner-ID32 then optional rate as above.
Total file cap 2MiB and exact no trailing bytes. Outcomes are
caller-reported hypothetical observations, not actual contextual
or signature validation. Orphan scope ownerB representative, open100,
producer events101+i, revalidation at200. All actual receipt content
required and matched to archive. Repeated producer does not reschedule;
exact parent outpoint output index/value/script, UNACCEPTED_DAA
u64::MAX and false coinbase/authentication, no cascading; report
unpopulated/partial vs ready-for-contextual-revalidation explicitly.
Native mass calculations and provisional fee only from referenced
archived outputs; no proven fee or UTXO. Typed RBF precedence preserves
reported accepted/duplicate, disallowed orphan, validation/context
before reported replacement conflicts; HighRpc forbidden, LowP2P
strict f64 rate comparison; zero or missing rates, all-conflicts
before would-pass. Never actual removal, next wave, admission,
broadcast, or current readiness. Revalidation rejects stale generation
and wrong representative owner using actual sealed scope.

# BK-IVY-RECONCILE-003: new received-version component checkpoint

Date: 2026-12-27, current main bda343b8aff0240ca8945ed540eaceb6bd1d2868. ARCHITECT.json b3d1ae4e2db0e6d61024f19521356046ccfa23e5. Rust reference remains 2607c4629fe3eddad4e957247c6955358fc96e04. This is a *new* reconstruction, not the missing older private candidate.

## Inputs and source provenance

Pulled 24 authorized public source/ledger blobs at exact main via the GitHub read connector. Independently reconstructed and verified 17 source files against the merged PR 119 stage SHA-256 ledger, including both provider sources, receiver entry/graph/pins, and the original pure wire dependencies. All 17 hashes were exact. The preceding morning provenance report verifies 72 distinct Git pins in current main.

New source-only candidate under candidate-source:
- `on-demand-wire/wire.blood`: selects only protocol 10 or 11 after checking the actual decoded reader Version against the finite isolated archive-lab profile. Rejects a second Version with either the same or changed value. The existing synthetic reader 17 and one additional synthetic reader 18 are the only accepted reader IDs; server ID 232 remains exact. Wrong network, agent, address, subnet, services, relay allowance and malformed envelopes remain refused. These are synthetic profile checks, not cryptographic identities.
- `smt-live-client/peer_service.blood`: removes connection-index protocol assignment and logging. The existing handler accepts/selects the first Version and only then sends its matching Version and Verack. It refuses Verack before its Version reply. The server's connection status records the observed selected protocol. Proposed continuation after an explicit refusal is limited to an idle session with zero archive request or reply records and preserved service-currentness check (source-only; not socket-verified). No new listener, data store, authority implementation, block validator, wallet, or public network path.
- `received-negotiation.patch`: exactly the two changes above against the verified reconstructed stage. A dry run applied both with zero fuzz.
- `received_tests.blood`: pure deterministic tests including reversed arrival order, independent protocol values, second-Version refusal, v0/1/9/12/maximum-u32 refusal, the finite profile, framing/truncation, and preserved wire limits. No case is described as an actual concurrent connection.

## Verified now

- Exact recovered compiler: Blood 0.0.22 (#22a8a91f, store vintage #97d9c993), binary SHA-256 00ef5d447d5caaf6ee633e00cf645aeb4904c7fd9f0e381145721d99067bfc88.
- Pure component `blood check --all-errors --no-color`: exit 0.
- Pure component `blood test --engine vm --all-errors --no-color`: 8/8 executed and passed, no refusal/failure.
- Pure component `blood test --engine native --all-errors --no-color`: 8/8 executed and passed, no refusal/failure.
- Patch dry run: both existing staged files applied with zero fuzz, exit 0.
- All eight static source checks passed, including no connection-index version selection, same listener and original request path, original archive-only markers, and preserved gRPC message bounds.
- `COMPONENT-RECEIPT.json` SHA-256: 9ede975aca1e8696616d7f9b104b18956e26c5e7e9e0892385049491dbe6f49d.

## Remaining and explicit limits

Only the pure component was compiled. This does NOT yet establish that the complete source-qualified provider or requester links, that handshake order is accepted over actual gRPC, that the explicit refusal guard behaves correctly across genuine connections, or that the current serial accept loop admits two contemporaneous clients. The previously merged provider continues to serialize connections and retains its six-connection test-only corruption schedule. A full native integration needs the original 385/390-file dependency stages and verified archived snapshot/transaction fixtures, a separately reviewed schedule for uncorrupted successes/refusals, actual concurrent connections to the same provider and an exact original-data audit. The older local binary and fixture receipts remain inaccessible. No historical test is credited again.

The source-only patch leaves the full accepted decoder, header/Antipast cap and consensus/storage machinery untouched; the original full cap tests were not rerun. No actual socket, public peer, live/current authority, real funds, or remote write was used. No score point or completed assignment claim.

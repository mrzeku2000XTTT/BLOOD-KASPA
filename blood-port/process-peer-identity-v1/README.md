# Versioned process peer identity

BK-GROK-037-PROCESS-PEER-ID. Review 8206491244. Main is still
be2ccc255f745d8290ef76d4ee3466a01a1ae584 and still publishes
BK-GROK-036-R1-HOLD. PR 252 and PR 264 are not edited.

Public pin 2607c4629fe3eddad4e957247c6955358fc96e04:
protocol/flows/src/flow_context.rs stores Uuid::new_v4 once on the flow
context. Version::new reuses that id. Equality with router.identity stays
in the existing handshake owner. The lab formatter stays in
node-genesis-dual-service. This package replaces neither.

draw_process_peer_id asks std.sys.Random.bytes for 16 bytes and stamps
version nibble 4 and variant bits 10. A short read or a random failure
returns None. There is no zero id and no public seed. HeldPeer.body is
private, so another package cannot build a chosen id. peer_id_bytes gives
the same HeldPeer back with a copy of its bytes. This package has no
daemon root, so it does not claim once-per-process ownership. No socket,
entry, or scheduler.

caps are [.Random]. test_caps are []. deps are []. Tests do not call
draw_process_peer_id. Tests are UNRUN. Runtime is HOLD. The lab fixture
of 16 bytes of 222 is unchanged.

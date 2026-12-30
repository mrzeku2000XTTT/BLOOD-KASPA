# Versioned process peer identity

BK-GROK-037-PROCESS-PEER-ID. Direct review 8206421196. Main is still
be2ccc255f745d8290ef76d4ee3466a01a1ae584 and still publishes
BK-GROK-036-R1-HOLD. PR 252 and PR 264 are not edited.

Public pin 2607c4629fe3eddad4e957247c6955358fc96e04:
protocol/flows/src/flow_context.rs builds node_id with Uuid::new_v4 once
inside FlowContext::new. Version::new reuses that same node_id. Equality
with router.identity is the loopback check. utils/src/networking.rs wraps
those 16 bytes as PeerId. The Rust files were read from the public pages
and are not committed here.

This package draws 16 bytes from std.sys.Random.bytes, sets version nibble
4 and variant bits 10, and stores the result in HeldPeer. A later keep or
draw_once on that value returns the same bytes. same_id is equality only.
There is no public entry, no socket, and no change to the fixed lab id
Vec.filled(16, 222).

caps are [.Random]. test_caps are []. deps are []. draw_once is not called
by the tests. Tests are UNRUN. Runtime is HOLD.

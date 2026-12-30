# BK-IVY-RECONCILE-040: historical first body readiness (source only)
 
Activation: https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/216#issuecomment-8172307644
Independent predecessor review: 8172302870; complementary scope 8172484539.
Base fd2f43cc3ec8827e26f20b76c7fa6a98ce031d88; frozen PR216 fde6d20d84fb5c51afa31007655b0a86c166de66.
Reference Rusty Kaspa 2.3.0 2607c4629fe3eddad4e957247c6955358fc96e04.

This versioned overlay retains the original four nested owners and their exact processing logic. No canonical source overwrite, new owner, body fetch authority, actual output, body admission, new proof reopen, socket, or current/live claim.

Exact original owner paths and copy-only stage provenance:
- archive-ibd-witness-loopback/common/wire.blood Git e51f49e8def7a56d3bd543e41cef53559befaadb, 18888B, staged ordinary-wire/wire.blood row142;
- archive-complete-ibd-loopback/common/complete.blood Git39718191a8ddca887dbf15b949d6b50fded75ab9, 14753B, staged live-wire/complete.blood row117;
- archive-live-smt-ibd-state-loopback/common/join.blood Git1f155f259b304995eef61a101b9ed09dd095f068, 14484B, staged smt-live-wire/join.blood row364.
The original SMT-stage ledger Git00ad8c96c1a885da33e8a4e274fe41d3601c1fe0 and copy-only stage sources Git241df204..., 88d537..., ab552234... preserve these bytes. Both original #216 cold source and its map are exact. The unchanged ordinary ibd/session.blood row99 Git33374aafee412ee2007f0d1c651e73d754f870c8 declares actual HeaderRef hash/root and Session fields.

Actual owned readiness: the original witness Consumer's DoneHeaders handler checks 115 historical headers, 5 header chunks, actual Session.HeaderGate, and switches only archival phase to Bodies with batch1/body0. Original ordinary Session ingests and retains each received hash/root; the separate current consensus gates after_headers and allow_body_fetch are not invoked. At first-body readiness require actual protocol11/route77, loc5, hdr115/chunks5, body0/batches1, actual ordinary Session.HeaderGate, 115 retained headers/five chunks and empty lower batch/zero indices/zero body counters. Compare ALL115 actual received header hash/root against existing pinned Prepared.expected and exact row order. Compare genuine held field58/77/0 payload with existing owner body_request(s.p,0), whose first99 identities are derived solely from the qualified Prepared; return Bool only, no request emission or exported authority. Complete and SMT wrappers read their actual nested Consumer in Ordinary and require actual pruning/SMT readiness. They do not create an owner or call a transport. Cross-file fields are existing non-private lower Session fields; typing/moves remain uncompiled.

Exact public metadata-only FIXTURES.json Git3fcc1fccf92ac3493eb2322dfb599c3433683173 rows320-342: prefix320 plus 11 sent,11 received,54684 app bytes yields exclusive342: 15 out,327 in,285096 app bytes, offset286818 (12+342*5+bytes); i341 recv43 DoneHeaders; next outgoing i342 field58/77/0, encoded length3571, SHA deaebf5633397c54b32f1bdfdb78d6eb4f7d5a94f170f79f0319fe6c592c49b4, metadata only. Existing body_request constructs first99 ID payload, no raw fixture studied. Actual inner event counters include pending outgoing; outer cursor at exclusive342 has not matched it.

Private outer route adds 320->342 then342->459, preserving all prior pure legal paths and both #210/#216 proof checks. The same moved cursor invokes actual nested readiness at pause342, refuses Binding on absent/mismatched pending/metadata/actual readiness, then existing one replay loop still compares actual encoded pending bytes at i342. No third proof reopen; old finish and late proof/high-state/service checks intact.

Two new lexical pure tests: 13 added window assertions (two accepts, eleven invalid) and 9 metadata-shape assertions (one shape-only accept, eight alterations). Synthetic empty payload in metadata test is NOT sufficient for body readiness; actual nested predicate binds existing first99 identities. No actual Consumer/owner fixture or actual test execution. Actual historical packed input/paired proof-state owners and generated vector and isolated runtime remain unavailable or unqualified. Static independent source and map checks pass only. No typecheck, compile, stage, raw retrieval, network, actual current admission, funds, or self-merge.

Prospective map400 replaces exactly rows46,117,142,364; other396 unchanged, no additional manifest paths. Map SHA256 bcb463fb86646a8be5aae80865550140c41a421d176c0573183a3d27ccd4c723. All layers preserve prior implementation byte-for-byte apart from exact cold cursor substitutions and appended predicates/tests.

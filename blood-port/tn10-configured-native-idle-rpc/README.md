# Native configured idle RPC readiness, actual local proof

This is a tested additive overlay of the exact existing configured 107-package / 475-file native Blood daemon stage (PR130). It does not replace the prior owner or claim public-network synchronization, an independent current-network authority, all RPC methods, or always-on production service. The pre-peer operator path is kept within the prior bounded loopback lab only.

## Actual verified change

The configured listener previously bound peer and RPC ports but waited for a matching P2P Pong before servicing any RPC. Before the first peer is accepted, the new configured path can service one bounded read-only stream with only:
- GetSyncStatus (1094), false sync from the existing pinned genesis scope reply (1095);
- GetConnectedPeerInfo (1016), empty list (1017) from the actual idle roster.

Nonempty health payloads, other methods, and non-idle roster reject in this pre-peer dispatch. The standard peer-phase method dispatcher is unchanged. No new RPC method, new capability, permission, current access, transaction or funds, and no new connection slot. An optional pre-peer stream consumes one of the existing two total RPC connections; if used, the next active stream is the second and the server exits after peer disconnect without waiting for a third. Standard peer-first active and post-empty streams still execute in the previous order. Peer-first is preferred where both poll events are returned ready. The old six-second startup budget is retained, but exact wall-clock deadline enforcement under slow-client/poll-driver races and simultaneous readability have not been independently verified; no such guarantee is claimed.

## Actual execution receipt

Blood 0.0.22; exact base stage manifest SHA256 `2b6501d23f4540f5f3ed2e6e47d2515734879ec900943fe275e174f2add857ab`. All 475 source inputs rehashed; four source files change, 471 byte-identical; exact new manifest `c4be53773542eef90f8d24625d653e8768dacf98f1d6a614ecac32f5928a1f46` (9,175,165 source bytes). The independently replayed V2 tests included the existing zero-tick roster refusal before transitioning into the Handshaking phase.

- Pinned original official protobuf schema check passed.
- Type check of dual and native-node passed, both lint outputs zero findings.
- All six dual tests passed **6/6 VM and 6/6 native release**.
- One fresh combined native release in isolated 700 MiB hard-capped tmpfs, completed in 69.770 seconds. Binary size 4,276,144 bytes, SHA256 `9c55a7f024d61d90ba14d4ad91a8e1d8b1f57cb02c2cb49a7ff14fc59b8edfdd`. Peak allocation 442,249,216 bytes. Neither original compiled artifact nor current live data touched.
- The exact original configured listener verifier plus pinned idle tests passed, exit 0, 24.782 seconds. Five previous configured service runs across v10/v11, cross-version, fixed/ephemeral ports; 65 pinned exact fixed RPC responses and independent official-schema active peer decoding, plus post-peer empty roster. Twelve preflight refusals, occupied RPC cleanup, real SIGKILL and explicit same-state recovery.
- Two additional real service runs: v11 answers both pre-peer health queries; v10 refuses a genesis-header query with gRPC status 12 and no message. Both then complete a genuine isolated P2P/Pong and active RPC with 26 further fixed comparison replies and peer roster decoding. The receiver proves exact pre-peer fixture tree preservation, non-lifecycle storage unchanged across all runs, and actual normal clean shutdown without waiting for or opening a third RPC.
- Health sync-status bytes are exact pinned Blood fixture plus original schema, not independently obtained live original daemon RPC data. Public-network state is still unsynced; no current admission or active current UTXO. This updated binary is different from PR130, so its prior 90-process archive-command runtime is not attributed to this identical-source-except-overlay executable as a fresh result.

Seventy-three original acquired archival-generation files were SHA-checked before copying into private test scratch. The original source and new complete stage bytes rechecked unchanged after testing. Raw receipt SHA256 `9012d353d1e1ab54e4232841c4172e1225c3d054f1d3facfc1b0f4ab37e571f3`; its sanitized actual result is VERIFICATION.json. No raw receipt, ports, packet captures, executable, credentials, private fixture contents, or current storage are included.

An earlier precompiler materialization attempt stopped before any compile; the child GNU patch output was not retained and its exact reason is unknown. The successful fresh run used deterministic exact hunk replay, same source bytes, mount guards and limits. No behavior change was introduced by the launcher correction.

## Contents and source replay

This is a deliberate independent additive package, not replacement of pinned previous source/fixture ledgers. The exact four tested Blood source files are in overlay/dual; the exact tested expanded verifier is overlay/verify.py. The two diffs document the bounded change. BASE-STAGE-SHA256.txt and FINAL-STAGE-SHA256.txt pin complete prior and resulting 475 files; the public original file Git blob identities are listed in PUBLIC-PINS.json (main PR136). To prepare a fresh stage from the earlier exact configured native stage:

```sh
python3 apply_verified_overlay.py --prior-stage PREVIOUS_EXACT_STAGE \
  --original-verifier ORIGINAL_EXACT_CONFIGURED_VERIFY_PY --new-output FRESH_ABSENT_DIRECTORY
```

The source-only helper copies only pinned source files into a fresh directory, verifies all resulting hashes, and does not build, start any process or enable networking. This full convenience copy helper is source-reviewed; the actual successful run derived the same target bytes via exact hunk replay. For a separately authorized reproduction, use the previous exact configured stage recipe, isolated disposable fixture copies and original pinned official schema include correction; compile using this new complete stage. The exact tested wrapper verify_pinned_listener.py loads patched verifier bytes while keeping original repo-relative helper paths and the prior pinned official schema correction. Maintain the existing hard tmpfs cap, read-only parent/workspace, no-external-network namespace and loopback-only verification; do not trigger a second live/external connection or claim deployment.

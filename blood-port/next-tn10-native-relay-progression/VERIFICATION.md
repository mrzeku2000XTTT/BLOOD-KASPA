# Fresh integrated native relay verification

- Exact recovered/verified20 base source ledger 97af578d…
  Reproduce relay source with pinned relay parser 8a324a74… and
  original manifest 8485de1e… (deterministic cap adaptation only);
  independently source-only reproduced exact final ledger
  fb26092b4aef4a9cd48ec2339a0bae052bd0fcd55ab2a8a686124581b889725e.
  459 previously existing source files unchanged; only 4 dependency/
  dispatch/workspace files adapted. Check and lint zero in both
  native acquisition and node. Release 26.033s. Actual binary SHA256
  24daceaa54f42bca178e1495ced3cb2f09431743a457006035408b4d37820371.
- Actual fresh official Testnet10 v2.3.0 reference binary SHA
  1f5a7f21727488f0b579fd996a6b900c228a01a751fd05d9465c79cce4c80899
  on one isolated lo-only v11 stream. Exact locator/header/full/split
  then actual RequestRelayBlocks10 route400 / Block2 response400.
  Exact independently encoded request SHA
  6a0b535b69d78d8eb340f53b419f881034c0a94fa49fa28acce234d0f6fbbbef,
  exact genuine prior original relay response SHA
  0b960d05059353a3c92714ce4c41900fe6a3f13dd217796c3541b76bc1a996b0,
  all canonical genesis coinbase/full hash/id/Merkle match.
  Hypothetical known INV skip and locator local refusal, no actual
  unsolicited INV or locator sent, no IBD completion/authority.
  Actual current source rechecked; 70 original/working files unchanged.
  verified-relay-reference.json.
- Eleven native archive replay controls pass. Two structurally exact
  positives using actual persisted target23 original header/body and
  illustrative INV/locator, same route401. The known genesis claim is
  expressly only a local known-body witness, not ancestry; target body
  remains isolated and locally unauthenticated. Exact durable digest,
  root, tx IDs/full hashes and source checked. Nine refusals including
  wrong source locator, route, high, pin, framing and arguments.
  All70 original/working files unchanged. verified-relay-archive.json.
  Fixture generation and actual run manifest pinned separately.
- Independent profile fresh execution on same binary **42/42**:
  six independently re-encoded archive positives (routes417/418,
  source-visible claims, repeated/claimed genesis, coherent older),
  28 archive no-write refusals (including unrelated genuine body/header,
  outside-source claim, malformed/direction/route, roster/marker),
  six pre-socket zero packets and two actual official one-stream
  reference cases. Ten exact app envelopes in actual reference, prior
  genuine bytes verified independently against captured oracle. Held
  exact final real Block2 in wiretap, swapped coherent older marker
  trio before forwarding, stale current scope refused and state restored.
  All99 original files rehashed unchanged, all copied-state checks
  passed; original actual fixture SHA unchanged. No extra or partial
  application packet. independent-relay-receipt.json, recovered QA
  generator and exact independent harness included.
- On this exact new binary old postbody and controlled literal
  one-proof paths both passed actual fresh isolated reference. All70
  files unchanged, no public operation added or external route.
  verified-preserved-postbody.json, verified-relay-preserved-optin.json.

No live current validation, orphan pool insertion, relay scheduling,
current IBD or state mutation. No public peer dial, mining, funds,
keys or signing.

# Query a real acquired candidate through the native Testnet 10 node

A read-only command in the same compiled Blood executable that acquires and persists the candidate, not a standalone fixture evaluator:

```text
node --offline-acquire PREFIX ROSTER_FILE ROSTER_SHA256 candidate-review BLOCK_ID
```

The only candidate-specific argument is its lowercase 64-hex block ID. The caller cannot supply a balance, parent status, body-valid flag, gate result, or validation clock. Use the node's existing native `init`, `seed`, and `body` operations to create a genuine offline acquisition generation from the reviewed archival fixture. The command reopens the currently active generation from disk on each run. It refuses to guess when data, the current pointer, or the authority binding is missing.

## What crosses the boundary

1. Verify the bounded roster and each source, replay the persisted acquisition and check that the recovered lifecycle and current catalog match. This reuses the existing offline native startup and persisted-generation issuers.
2. Locate exactly one visible candidate by block ID, bind the source’s canonical header bytes to the verified bundle, and return the no-skip, declared-target proof result. The reference clock is archival, not an authenticated historical wall clock.
3. Extract the direct parents from the bound header index. Query each against sealed local node authority, which presently knows only the configured Testnet 10 genesis body. Being visible in a capture does not establish local acceptance.
4. Ask the durable catalog gate about exactly that pipeline row, including equality of any canonical isolated body bytes. Return its actual ordered write barriers, not caller-declared judgments. Isolating a body clears only the `BoundBody` barrier. It does not establish accepted-past UTXOs, contextual transaction validity or spending authority.

A successful read emits JSON even when its answer is **not admitted**. An unavailable or conflicting input returns exit 2, a reason on stderr, and no success JSON. Read-only queries never promote a header, grant a write capability or change node state.

## Reproduce

Run `bash test.sh` using Blood 0.0.22 and a hydrated, reviewed BLOOD-KASPA source tree (`HYDRATED_SOURCE`). It uses the existing locator/unified staging pipeline and an offline build. The verifier spawns the compiled node in separate OS processes, independently derives direct parents, header ID and body digest from original archived bytes, snapshots every state file around each read, and exercises a missing active-generation pointer only in a newly-created disposable test directory. No peers, wallet, signer, mining, database download, or external network is required.

This is a real integration boundary for a persisted archived candidate, not successful public IBD or a new consensus rule. The application can now distinguish what this node acquired, what isolation actually verified, and precisely which local authorities are still missing for the block it was given.

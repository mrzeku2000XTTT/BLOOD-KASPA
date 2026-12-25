# Relay/orphan diagnostic retention and durable review

The independent Blood reimplementation of Kaspa must eventually own the actual peer relay/orphan queue, validate blocks and sync Testnet 10. This bounded step prepares durable diagnostic dependency receipts and tests their crash/restart boundary. It is **not** that live orphan pool. No actual pool insertion, root request, missing-parent authorization, consensus retry, current admission, UTXO write or sync authorization is issued.

Pinned upstream Rusty Kaspa v2.3.0 source is `2607c4629fe3eddad4e957247c6955358fc96e04`. See exact source hashes in SOURCE-SHA256.txt. Its orphan pool uses real consensus status, bounded random eviction preserving candidate ancestors, and post-IBD revalidation. Its orphan IBD conditions are a DAA-relative heuristic; it does not implement the local TTL in this module. The scheduler worker independently verifies the exact BFS missing-root semantics from pinned Rust. **120,000 ms is only a local diagnostic-retention policy for these review artifacts.** It neither defines upstream consensus/pool eviction policy nor authorizes actual block deletion.

## Actual scope and atomicity

The core starts from a fixed mode/source/generation/catalogue/lifecycle/local binding. A private review pins an exact target, ordered roster digest, missing-root list and candidate-ancestor list. One batch (up to eight reviews) must validate completely before replacing the single diagnostic marker with one existing physical journal frame. Every staged entry has an exact local first/expiry time, and an exact source receipt pin remains remembered throughout the bounded diagnostic session after expiry; the same receipt cannot be restaged. A distinct fresher receipt for the same candidate is possible only after existing entry expiry. The lab limits are 16 active entries, 64 seen receipts, 64 roots/ancestors per review and 16 steps; these are bounded diagnostic limits, not Kaspa's actual 1,024 orphan limit.

The existing kaspa.persist snapshot codec and kaspa.journal encoder/replay are reused unchanged. A caller-created private stable /tmp/blood-relay-orphan-… directory is required. Its diagnostic filenames are separate from node files, one writer only, no live data directory. The disk pair is create-only, append-only during the test and exact-prefix checked after each append. Cold recovery requires the identical complete private plan and exact persisted bytes; valid partial prefix/torn/corrupt/different scope or report cannot authorize a complete receipt. It uses a single diagnostic marker under key 28,1 in a separate local artifact, not current node state. There is no checkpoint rotation, silent tail discard or real pool deletion. No public peer, key, signing, mining or funds interaction.

## Verified archive core

Independent Python checked all 221 exact original header BlockHashes from the official Go custom-pruning archive (`skip_proof_of_work` explicitly true). This is actual archival input only, **not TN10 history or current chain state**. Three candidate block IDs (rows 206,210,220) and four independently shaped real ancestor/parent rosters used. Diagnostic scope c8199433025a739839b44d1df11caa2c553039aac2a2e8709850eb70716eb18e, archive source e75433a03fc9fa2f46c6df86665064fbb20b523641d19852c99a179147e084a3. Different actual TN10 current source pins are used for negative scope controls only.

Blood check and lint passed (0 findings), VM pure 1/1, native 2/2. Independent physical journal encoder reconstructed each frame and checked image/WAL hashes:
- Frame 1 two-stage receipt batch; frame 2 additional receipt.
- Frame 3 exact expiry of the first two entries.
- Frame 4 different exact real roster restages one block, old receipt remains forbidden.
- Frames 5 and 6 expire the remaining entries.
- Six frames, 298-byte baseline, 38,888-byte WAL SHA 91df3c4a0af1fc20d0ab26d06c2d636fb538d14a879c00e11893a8490586a03b and final snapshot SHA 2b11dac6776eadd6945b90f30b4d4d793d9b7a2462252a59ad0c1c37dd08d322.

Negative test controls include duplicate target within one batch, exact duplicate receipt replay after expiry, wrong source scope, old time, future expiry boundary, empty roots, duplicated roots/target, no-current authority, bad path, already-existing files, every complete partial prefix, torn final WAL, corrupted frame and corrupted checkpoint. Real existing native Store create/append/read/reopen ran against disposable files. Fresh receipt `VERIFICATION-CORE.json` SHA060843e7e0f30f6fdbe9dec04dec87899e15083f5c7924db4c26f2c18b72f5f3.

## Current-source typed adapter

Only `current_begin`, `current_stage`, `current_expire` and `current_recover` in current.blood can prepare a current-source diagnostic Plan. They derive scope from an actual read-only sealed TN10 View (only locally authenticated configured genesis, no current acceptance). `CurrentInput` contains an opaque relay observation target and ordered hypothetical pool; the adapter re-runs the independent scheduler against View's actual LocalAuthority, recomputes exact original body digest and compares canonical header, transaction IDs/full hashes, Merkle root and isolated source body evidence for **every** member. Review window is checked and exact raw records are committed by scheduler roster digest. No caller-supplied status or current-root authority is accepted. Incomplete, changed or stale current scope refuses. Actual current acceptance remains false.

The shared relay-v2 source plus exact scheduler source was copied into isolated check-only source, with only staged .Fs manifest ceilings adapted to preexisting runtime package capabilities. Frozen relay-v2 source ledger fb26092b4aef4a9cd48ec2339a0bae052bd0fcd55ab2a8a686124581b889725e, combined checked ledger 1bccf5511ead770d8c95738bf330d858269818062263ebb47c2f91fd09b7df8f. Stronger current adapter check and lint 0 passed. **No current native command execution claimed yet**; this is for next shared integrated runtime/test, not a second independent node build.

Reproduce core: `python verify.py HYDRATED_PINNED_SOURCE NEW-RECEIPT.json --blood /path/to/blood`. Reproduce integrated source-only stage: `python overlay.py FROZEN_RELAY_V2 NEW_STAGE FROZEN_SCHEDULER`, then from NEW_STAGE `blood check relay-durable` and `blood lint relay-durable`. All tools operate offline and only diagnostic temp files.

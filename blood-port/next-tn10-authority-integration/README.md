# TN10: exact terminal proof review in the unified native node

An additive safeguard between a persisted Blood candidate review and the next pruning-IBD requests. It belongs to the independent native Kaspa rewrite described in NORTH_STAR.md. This does not implement a new chain, use a Rust runtime wrapper, or authenticate ordinary current pruning proof consensus.

## Pinned source contract

Official Rusty Kaspa v2.3.0 commit `2607c4629fe3eddad4e957247c6955358fc96e04`:

- [ibd/flow.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/ibd/flow.rs), `sync_and_validate_pruning_proof`: first validates full proof against current consensus; refuses a proof ending at configured genesis or the current adopted pruning point BEFORE sending the trusted pruning/anticone request. Full pruning proof agreement, trusted data/finality, staging headers/timestamps and state import come later.
- [messages.proto](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/p2p/proto/messages.proto): v11 proof frames 64 and 65, request proof field 48, anticone/trusted request 40, UTXO request 44, SMT request 59.
- `rust_reference.py` verifies exact pinned source hashes and compiles the two source guards with only the async current-point lookup and error type adapted. A separate ordinary-point control passes the necessary two guards, not full consensus proof validation.

## Actual integration

The new command in the prior ledger-verified unified state-readiness/native acquisition node is read-only:

    blood-node --offline-acquire PREFIX ROSTER ROSTER_SHA proof-terminal LOOKAHEAD_PIN [FRAME_BUNDLE SHA]

The `read_terminal` function reads the existing startup view and reuses `state_view`, which already checks the exact source/lookahead, opaque local genesis authority, independently verified current candidate, generation, catalog and the real current-import gate. It derives the target, declared pruning point, candidate review pin, source pin and generation from that persisted view, not from a caller-stated report. No cleanup, write, transport or state import is permitted.

`replay_terminal` uses the **unchanged** existing `kaspa.pruningwire` proof-session parser and terminal rules. The bounded external file envelope is a local fixture container, not a Kaspa message: magic KBPTERM1, u16 protocol 11, u32 route, independent claimed point (32 bytes), u16 frame count, then each exact raw message preceded by its u32 byte length. Total file <=1MiB, <=512 frames, <=256KiB/frame. Whole SHA-256 and full exact byte exhaustion required. The parser checks route, descending levels, field 65 end, level-zero terminal identity. `fixture.py` validates the full original capture SHA-256 and each frame hash, then packs all 251 genuine proof chunks and actual terminal from the independently captured official isolated TN10 reference. No network operation during this step.

The result separates:
- incomplete/no proof: obtain the complete peer v11 proof after appropriate IBD negotiation;
- proof ending at the known local genesis: cannot advance this ordinary proof path;
- proof ending at a different point: does not establish THIS current candidate's declared historical point (not necessarily an invalid remote proof; its own context still needs review);
- matching terminal but canonical proof headers missing from exact persisted fixed-PoW source: enumerate the missing rows, not silently adopt them;
- if all proof headers match, use the existing retained structural proof/trusted-history gate over canonical persisted source and actual per-level proof rows. Missing trusted history, shape refusal or absent full consensus proof authority remains a blocker.

The next trusted/SMT/UTXO request flags and state-import/synced flags stay false. The implementation never mints a permit from syntactic proof completeness, never reuses the genesis empty UTXO root for a remote ordinary block, and never asserts that a source digest authenticates all history.

## Bounds and remaining gate

This is a deliberately bounded captured-fixture proof review, not a production network-size proof download or live sync. A genuine current ordinary pruning proof, full weighted GHOSTDAG/MLS compare, retained selected history, DAA/PMT, validation stage, root-authenticated SMT/UTXO and active durable commit remain to be acquired and verified. Different remote current pruning point may legitimately be newer than a candidate's declared pruning reference; refusal here is a scoped evidence decision, not a global network-invalid verdict. No ordinary proof acceptance path exists until those checks pass.

## Reproduce

Use an isolated hydrated source checkout with the actual public corpus and official reference source files verified against the pinned commit. Native and VM tests stage previous unified state-readiness code unchanged, verify its full staged file ledger, and add only the new command, same proof wire library, and tests. No external services needed.

    HYDRATED_SOURCE=/path/to/hydrated/source BLOOD=/path/to/blood RUSTC=/path/to/rustc ./test.sh

Optional CAPTURE24_WORKSPACE points to an already generated exact independent 24-row source test store; the runner copies it to scratch. The CLI verifier requires its generation/candidate pins match the original independent oracle. Corrupt proof fixture controls are only saved in scratch, never to the candidate store.

### Measured result

Compiler check passed. All three VM and all three native-engine tests passed, including actual historical proof replay and wrong terminal-point rejection; all three compiled Rust oracle cases passed. The native unified CLI built successfully and independently reopened the genuine 24-row captured candidate's eight-generation state. Two exact proof-terminal reports and five malformed/pin/point/route/terminal refusals passed; all 70 persisted files remained byte-identical. See VERIFICATION.json for actual IDs, generation and hashes. This is real native terminal-stage refusal, not ordinary proof success or live synchronization.

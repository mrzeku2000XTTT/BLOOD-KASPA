# BLOOD-KASPA — full Rusty Kaspa parity register

User requirement: everything the selected Rusty Kaspa release supports must be supported by the finished independent Blood implementation. Same protocol and network, different implementation. Native runtime cannot substitute Rust reference code or SDK adapters.

Pinned baseline: official Rusty Kaspa v2.3.0 `2607c4629fe3eddad4e957247c6955358fc96e04`. Additional separate target: TN14 prerelease `e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff`. Maintain separate activation and network profiles. Do not silently promote draft proposals or experimental rules.

## Definition of 100/100

Every user-visible functional capability of the pinned release works in the independently running Blood implementation: consensus and all applicable activation paths, synchronization, pruning and reorgs, P2P, mempool, RPC, indexes, notifications, wallet, signing and transaction tooling, mining interface/template generation, SDK-facing and platform interfaces, diagnostics, operational resilience, and security. Equivalent behavior is required; implementation structure and dependencies can differ. Mainnet production readiness must be independently audited. Testnet-first development does not authorize mainnet operations. Examples, fuzzers, benchmarks and testing utilities must have equivalent verification or documented replacement.

## Engineering estimate (not translated-file percentage)

Score each category for delivered, independently tested **integrated capability**, not file count, test count, or worker activity. Partial points are conservative judgment. No category is complete until end-to-end acceptance criteria pass. Report a new integer only after meaningful evidence, along with the checkpoint and limitation. The current estimate is 24/100, not a measured statistic.

| Area | Weight | Current estimate | Required acceptance evidence |
|---|---:|---:|---|
| Fundamental codecs, math, crypto and network profiles | 15 | 5 | complete canonical encodings/crypto and activation parity, invalid cases, native independent execution |
| Consensus, DAG, transaction/rule/commitment validation | 25 | 4 | independent full consensus across active rules, reorgs and real blocks |
| Durable state, pruning and recovery | 15 | 5 | current authenticated states, restart/reorg integrity, proven pruning and resource bounds |
| P2P, IBD, peer management and relay | 15 | 9 | real peer sync, full flows, unsolicited/adversarial handling and recovery |
| RPC, notifications, indexing and client interfaces | 10 | 1 | full compatible method and event coverage against reference behavior |
| Wallet, mining interfaces, CLI and additional services | 10 | 0 | compatible end-to-end user features with audited signing and production safety |
| Release parity, performance, security and operations | 10 | 0 | reproducible native releases, interoperability/soak/fuzz/security audits and supported platform behavior |
| **Total** | **100** | **24** | **all acceptance criteria required** |

The prior 16 included actual isolated official-reference proof transport. Score 17 adds independently observed integrated, same-session native trusted-history request and real official genesis history/refusal, plus separate controlled complete structural history-stream and archive consumer checks. It does not establish authenticated current metadata, public sync, or a full consensus implementation. 18 adds the actual current-source native header diagnostic (real isolated official locator/equal-genesis empty range) plus a separately reconstructed nonempty range of three original canonical headers verified against captured source, fixed PoW, ordered credits and direct parent/DAA/blue-work context. It does not authenticate current history. 19 adds the integrated native same-session actual full and split configured-genesis body receipt and exact source-bound archived body replay, canonical original transaction identities and root, 36 independent native integration cases including same-root ambiguity and stale generation. No live current state. 20 adds the recovered and freshly reproduced integrated post-body completion/authority guard: actual isolated reference same-stream full/split, two distinct local missing-list passes, four generation boundaries and explicit missing-orphan refusal, independent structural source-bound generation audit and 20 integrated native QA cases. This does not constitute a completed live IBD. 21 adds actual isolated official known-genesis relay full block request/reply, independently pinned wire evidence and separate source-bound reconstructed relay/locator handling (42 independent integrated cases), with no current relay authority. 22 adds integrated, independently checked orphan dependency scheduler and durable diagnostic retention: exact archived sibling dedup, two distinct same-source fixture generations, independent physical journal and cold recovery, 46 integrated controls. Point allocated to durable state/recovery, not further P2P credit. No actual current orphan insertion. 23 adds integrated native transaction request and relay diagnostics with independently verified actual isolated official NotFound on the same isolated reference transport stream, atomic owner release and stale-generation refusal, plus exact canonical signed archived transactions (including full-hash tamper refusal). 60 offline and 8 isolated/preflight integrated independent controls passed. No real live mempool admission, authenticated current transaction absence, or public sync. 24 adds the integrated native historical-only revalidation and multi-owner transaction request retention, with exact scope, ordering, provisional archived input and mass, reported-only RBF decisions, independently reconstructed request lifecycle and atomically retained peer journals, and actual cold recovery across distinct valid same-source generations. Independent 55/55 revalidation and 38/38 cold replay cases passed. Point allocated to durable state/recovery. No real current mempool admission, validated live RBF conflicts, or current state authorization. Next focus is integrated historical consensus admission with exact independently verified parent and durable UTXO readback, and eventually genuine current sync. Further points require materially different integrated capabilities; do not score fixture repetition. The final score remains calibrated against all categories.

## Source inventory

`rusty-kaspa-v2.3.0-inventory.json` is mechanically derived from the pinned Git tree: 67 explicit workspace members; 71 tracked Cargo manifests (including root and three extra packages). Every entry stays open until full equivalent behavior is certified; scoped partial verification is recorded in its relevant implementation receipt. Feature names are input to acceptance coverage, not evidence they are active on any network.

## KIP coverage

KIPs are supplementary specifications and help find omissions. The pinned actual Rust code and per-network activation configuration determine what is implemented; KIP-1 guides the staged migration approach. The following source mentions are a starting index, not a complete list of KIPs or a statement of their activation/status:

| Explicit KIP reference | Source paths |
|---|---|
| KIP-4 | `consensus/src/processes/difficulty.rs`, `consensus/src/processes/past_median_time.rs`, `consensus/src/processes/window.rs` |
| KIP-9 | `consensus/core/src/config/params.rs`, `consensus/core/src/constants.rs`, `consensus/core/src/mass/mod.rs`, `consensus/core/src/tx.rs` |
| KIP-10 | `crypto/txscript/src/data_stack.rs`, `crypto/txscript/src/lib.rs`, `crypto/txscript/src/opcodes/mod.rs`, `testing/integration/src/consensus_integration_tests.rs` |
| KIP-13 | `consensus/core/src/constants.rs` |
| KIP-14 | `consensus/core/src/config/constants.rs` |
| KIP-21 | `consensus/core/src/api/mod.rs`, `consensus/core/src/constants.rs`, `consensus/core/src/subnets.rs`, `consensus/smt-store/src/processor.rs`, `consensus/smt-store/tests/integration.rs`, `consensus/src/consensus/mod.rs` (+13 more) |

On every relevant assignment: map exact source feature and network-specific activation to canonical input, accepted/rejected outputs, reference tests and native Blood tests. Review applicable published KIP text when needed. Do not infer implementation from a KIP number, comments, or a proposal alone.

## Current acceptance boundary

- 16/100 verified on branch `ivy/node-integration-tn14`, commit `0c2d25787e522d5cbc91ead7e1ac84a8f5b11b94`.
- Actual native bounded proof transport exchanged a real official reference genesis proof in an isolated environment; independent 27-case transport safety regression passed.
- Historical archives and fixtures have precise labels; public current authenticated Testnet 10 history is still missing.
- 17/100: native trusted-history diagnostic verified on exact official reference connection; 16 independent transport cases (including actual same-session wire and separate synthetic positive) passed; current state still refused. See `../next-tn10-native-trusted-progression/verified-reference.json` and `../next-tn10-trusted-native-regression/README.md`.
- 18/100: integrated header-receive progression and same-generation evidence, independently verified 31 native integrated cases (genuine empty reference range, true archived nonempty replay, preflight and stale race negatives). See `../next-tn10-native-header-progression/verified-reference.json` and `../next-tn10-ibd-header-regression/README.md`.
- 19/100: native same-stream official configured-genesis full/split body requests and exact received transaction identity matched; source-bound real archival body replay and 36 independent integrated cases verified. Current authority and sync still false. See `../next-tn10-native-body-progression/verified-reference.json` and `../next-tn10-ibd-body-regression/README.md`.
- 20/100: after an executor reset, fresh native tests regenerated exact original 70/29 stored files, verified same-session official reference and two sealed local queries plus missing-orphan refusal, independently 20/20 integrated and 20/20 generation audit. Recovery recipes and exact/fresh source provenance retained; see `../next-tn10-native-postbody-progression/VERIFICATION.md` and `../next-tn10-postbody-generation-gate/VERIFICATION-RECOVERED.json`.
- 21/100: native same-stream official known-genesis relay Block2, source-bound archival INV/full/locator replay and 42 independent integrated positives/refusals verified. See `../next-tn10-native-relay-progression/VERIFICATION.md`. No current orphan pool admission or public sync.
- 22/100: integrated source-bound native dependency scheduler and durable private diagnostic retention/cold restart, actual shared-root dedup and cross-generation refusal, 46 independent native cases. See `../next-tn10-native-relay-dependency-integration/VERIFICATION.md`. No current state admission or public sync.
- 23/100: native transaction request/NotFound exchange against isolated official reference and exact archive Found/NotFound diagnostics; 68 independently verified integrated cases. See `../next-tn10-native-tx-relay-progression/VERIFICATION.md` and its independent wire/offline receipts. No live mempool admission, current state authorization, or public sync.
- 24/100: native historical revalidation, multi-owner diagnostic retention and independently reconstructed physical cold replay through 93 integrated cases; see `../next-tn10-native-mempool-revalidation/VERIFICATION.md` and `../next-tn10-tx-peer-cold-replay-regression/README.md`. All actual current authority flags remain false.
- Main remains owner-controlled. No real funds or mainnet testing without separate scope.

This register does not change the protocol or assign completion to Rust-backed wrappers. Read it alongside `../NORTH_STAR.md`.

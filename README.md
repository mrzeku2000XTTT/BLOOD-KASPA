# Blood Kaspa

An experimental independent implementation of the Kaspa protocol in Blood, tracking Rusty Kaspa v2.3.0 (commit `2607c4629fe3eddad4e957247c6955358fc96e04`).

**Experimental, not a synced node or production wallet.** The current v0.10 development code implements bounded consensus, state, storage and native protocol components in Blood. Genuine local reference-network tests are verified; public peers, full synchronization, mainnet operation, key custody and transaction signing are not enabled. The goal is the entire Kaspa implementation in Blood, with Rusty Kaspa used only as an independent reference, following [Kaspa's KIP-1 migration approach](https://github.com/kaspanet/kips/blob/master/kip-0001.md).

## AI collaboration

Coding agents: start with [ARCHITECT.json](ARCHITECT.json) and [AGENTS.md](AGENTS.md). Fetch the latest authoritative `main` before executing an assigned task (`ARCHITECT:SYNC`).

## Latest development checkpoint

### Owner-integration wave 8

- [Cold archival status RPC](blood-port/archive-dynamic-locator-cold-status-rpc/README.md): actual 20 isolated native HTTP/2 connections, original scoped sink/blue and typed current refusals, six pre-listen invalid-state refusals; exact persisted high/inverse scope6 and candidate copies unchanged.
- [Qualified index RPC wire](blood-port/receipt-qualified-index-rpc/README.md): 50 actual local native calls, 35 exact official protobuf replies, nine original blocks and 18 transactions, stale equal-root scoped identities and current requests denied.
- [Genuine cold sibling rollback](blood-port/archive-cold-sibling-rollback/README.md) and [canonical reapply](blood-port/archive-cold-chain-reapply/README.md): authentic source/body/versioned rows, canonical 660 rollback to657 and separate fresh reapply, exact original images; sibling661 not eligible for canonical writes.
- [Full header/compact coherence](blood-port/archive-full-compact-coherence/README.md) and [paired historical parent relations](blood-port/archive-paired-parent-relations/README.md): original header hashes and exact physical keys/lineage, explicit incomplete-parent refusal; retained generation and actual process-crash checks. Not full original compressed storage or serde/RocksDB parity.
- [Native typed receipt-gated wallet query](blood-port/native-wallet-notification-query/README.md) and [query consumer](blood-port/native-wallet-query-consumer/README.md): exact original historical indexed balances and official protobuf bytes; valid rehashed wrong amount refused by exact source provenance. No live wallet, state write or signing.

All development gates are independent source-scoped archival verification, not current admission or public synchronization.

### Owner-integration wave 7

Ivy PR #119 was separately reviewed and merged: [actual native archived provider and requester in both protocol versions](blood-port/reviews/ivy-pr119/README.md).

- [Reset-aware acquisition, durable commit and offline reopen](blood-port/archive-dynamic-locator-joint/README.md): actual native 9 isolated peer sessions/1,338 frames, real process kill after staged publication, existing typed joint writer recovers original 320 state and reverses it. Fresh native cold reads with no open peer, exact map and UTXO records, final 156 storage files match independent oracle.
- [Qualified archive index crash recovery](blood-port/receipt-qualified-index-crash/README.md) and [cold read consumer](blood-port/receipt-qualified-index-query/README.md): actual 3 process kills and exact equal-root sibling replay/rollover; 34 cold native processes, nine original blocks, 18 transactions and 665 typed UTXOs, stale or corrupt data refused without writes.
- [Cold body/sequence physical persistence](blood-port/archive-cold-sequence-persistence/README.md): exact two genuine original 660/661 SMT version rows; canonical 660 existing writer commit, cold10 exact keys and distinct sibling keys absent, 118,418-byte original image.
- [Native historical notification verifier](blood-port/native-wallet-notification-verifier/README.md): actual source-bound original-schema receipt consumer, 38 subprocess checks; canonical rehashed forged amount refused.
- [Exact pinned VirtualState fixture migration](blood-port/virtual-state-fixture-eager-migration/README.md) and [archival compact-header sidecar](blood-port/archive-compact-header-sidecar/README.md): 276 native calls/16 synthetic fixture process kills, 162 calls/4 actual archived compact cuts. No general original serde/bincode-library parity asserted.

All source-only bounded verification of actual existing archive owners, not current state admission or public synchronization.

### Owner-integration wave 6

- [Full native archival acquisition after actual locator reset](blood-port/archive-dynamic-locator-admission/README.md): ordinary and old tip313→320 reset receive 108 original bodies/216 transactions, recover identical historical state203→422; 149 requests/525 replies in seven isolated native runs, including five refused. Original local row319 companion is independently pinned, not counted as received. No persisted state/current authority.
- [Native historical notification export](blood-port/native-wallet-notification-export/README.md): original protobuf UTXO and DAA messages byte-matched via protoc, 23 cold CLI scenarios, 165 original fixture bytesets preserved. No claimed historical event order or live subscription.
- [Cold real body/sequence verification](blood-port/archive-cold-body-sequence/README.md): both actual siblings660/661 recompute exact KIP21 from signed accepted activity and prior physical state; independently calculated lane/root/context and 12 new refusal controls. No state writes or current authority.
- [VirtualState typed framing review](blood-port/virtual-state-typed-record-review/README.md): complete bounded original-source-derived field framing and compiled special SeqCommit/Pre conversion adapter. No actual serde/bincode library parity claimed; read-only.

### Owner-integration wave 5

- [Actual native dynamic locator reset](blood-port/archive-dynamic-locator-resume/README.md): existing compiled receiver, 8 isolated scripted-peer sessions and 178 exact locator frames; previous row320 preserved, reset changed high219 to220. Diagnostic only, not a new full acquisition run.
- [Receipt-qualified persistent archive index](blood-port/receipt-qualified-persistent-index/README.md): existing catalogue/journal owner verifies real 220→222 and reorg 222→221→222, four exact checkpoint images and no mutation on wrong evidence.
- [Native wallet reconcile CLI](blood-port/native-wallet-reconcile-cli/README.md): actual cold historical wallet command, 21 subprocess calls and all 165 original archive/node fixture bytes preserved.
- [Cold original body preflight](blood-port/archive-cold-body-preflight/README.md): genuine siblings660 and661, exact signed source/state/reward/body; 15 negative preflights and no status/current authority or writes.

All use existing owner components. Independent reproduction on isolated historical inputs, not public synchronization.

### Source reconciliation wave 4

- [Versioned diff generation-aware cache](blood-port/utxo-diff-generation-cache-reader/README.md) and [bounded singleton history](blood-port/versioned-singleton-history/README.md): exact original methods, native crash and stale read refusal, preserved 65 WAL generations. Singleton codec is synthetic, not real VirtualState consensus state.
- [Cold pruning eligibility](blood-port/archive-cold-point-eligibility/README.md), [sample transition](blood-port/archive-cold-pruning-transition/README.md), and [joined readiness](blood-port/archive-cold-joined-readiness/README.md): exact original historical ancestry/point constraints without admission authority.
- [Historical wallet notification bridge](blood-port/wallet-archive-notification-bridge/README.md), [event order](blood-port/wallet-notification-order-guard/README.md), and [scan reconciliation](blood-port/wallet-scan-consistency/README.md): explicit classification and stale-scan refusals; no historical arrival order inferred or live balance authority.
- [Receipt partition](blood-port/archive-sequence-receipt-partition/README.md) and [actual archived row222 assembly](blood-port/archive-receipt-assembly-regression/README.md): exact original positive sequence and independently calculated counterfactual missing-outpoint refusal; original archive contains no genuine declines.

Source-only bounded verification; public sync is not claimed.

### Source reconciliation wave 3

- [Durable UTXO-diff column clear](blood-port/utxo-diff-column-purge/README.md): exact original prefix behavior and eight native crash boundaries.
- [Watch-only archive events](blood-port/wallet-archive-watch-events/README.md) and [notification reducer](blood-port/wallet-notification-reducer/README.md): actual read-only archived changes and scoped maturity/event reconciliation.
- [Receipt-qualified archive sequence](blood-port/receipt-qualified-archive-sequence/README.md): original sequence commitments bound to actual validation receipts across 99 historical rows.
- [Cold archival traversal prerequisites](blood-port/archive-cold-traversal-preconditions/README.md): bounded original ancestry/traversal and missing-history refusals.
- [Stable source-bound locator negotiation](blood-port/archive-source-locator-resume/README.md): exact original request and envelope decisions; generated fixtures reconstructed from public archive source.

All are bounded offline/isolated development gates, not public sync or current authority. Ivy PR #113 separately integrated ordinary-header chunk handling, verified without widening generic/antipast limits.

The Blood-native node now has durable startup and restart recovery, an offline read-only evidence query, and a bounded mempool policy/state implementation. The existing reference-peer handshake works in both directions on isolated loopback. No public synchronization, non-genesis current consensus admission or production wallet operation is enabled.

- [Unified native state readiness](blood-port/tn10-unified-state-readiness/README.md): actual one-process acquisition and exact durable state review before local service, plus read-only review for actual persisted 24/32-header evidence. Known genesis is verified; missing current predecessor authority and pruning point prevent admission. All read-only files unchanged.
- [Native mining RPC refusal](blood-port/tn10-mining-rpc-refusal/README.md): actual unified node in both genesis-only and partial state responds in official protobuf schema; 18 template requests return explicit unsynced error and no block, including after peer disconnect. Separate archived review CLI only. No actual job, mining or submission.
- [Archive mining-template review](blood-port/archive-mining-template-review/README.md): verifies and reconstructs one original archived block template from actual authenticated archival history, exact historical rewards, transaction and header commitments. No nonce search, current template, mining or submission.
- [Single-running native witness and node service](blood-port/tn10-unified-running-witness-node/README.md): one real PID and dirty lifecycle epoch receives five original captured responses, commits each durable generation, expands its evidence, then serves actual local P2P/RPC and closes once. A separate actual SIGKILL during acquisition recovers exact staged evidence. No current acceptance.
- [Known-genesis ordinary IBD stage completion](blood-port/tn10-unified-genesis-ibd-completion/README.md): actual native isolated reference session proceeds through header, consensus, body and complete-evidence gates for exact configured genesis only. Zero new descendants/bodies, no current synchronization.
- [KIP-21 SMT cryptographic verification](blood-port/kip21-smt-proof-stream/README.md): native streaming BLAKE3 sparse Merkle tree and inclusion/absence proof checks, 320 actual archived sequence commitments, six reconstructed original archive wire contexts and independent stress vectors. No non-genesis live authority.
- [Historical pruning wire UTXO state](blood-port/archive-pruning-wire-utxo-state/README.md): original point602 987 exact accepted-past typed UTXOs, reconstructed native wire and strict streamed MuHash match original header and prior state digest. No live import.
- [Current MLS/state gate](blood-port/current-mls-state-gate/README.md): exact fixed-PoW current proof framing and conditional geometry, known configured genesis positive only; genuine ordinary current cropped proof rejects. Archived point206 proof geometry, UTXO and KIP-21 SMT context jointly match; no active current authority.
- [Historical pruning wire reconstruction](blood-port/archive-pruning-wire-history/README.md): 603 actual original canonical headers and 255 original archive levels; exact independently reconstructed candidate wire. Current 251-level observer correctly rejects that different archival profile; no live MLS or archive adoption.
- [Unified live configured-genesis proof](blood-port/tn10-unified-live-genesis-proof/README.md): actual fresh isolated official Rust proof and UTXO sessions received and validated directly in the same native Blood node. Current24 and local genesis paths match exact proof pins; same running process serves local P2P/RPC with preserved files. No ordinary current state imported.
- [Scalable pruning proof geometry](blood-port/scalable-pruning-proof-context/README.md): verified original archival 2,201/2,605-header level-zero projections, all 255 levels, exact conditional proof-work comparison and full retained application geometry. Historical fixture skip-PoW only; current non-genesis authority absent.
- [Actual official Rust pruning proof and UTXO wire interoperability](blood-port/peer-pruning-wire-sync/README.md): real isolated v11 fresh TN10 reference sends all 251 genuine configured-genesis proof levels and exact empty UTXO stream, independently decoded and reproduced twice; v10 and unavailable trusted/SMT responses correctly refuse. Native wire observers do not authorize non-genesis state.
- [Configured genesis wire authority](blood-port/genesis-wire-pruning-authority/README.md): actual captured reference proof and empty UTXO consumed through strict native proof comparison and layout, derives sealed configured genesis state only. No ordinary current pruning import.
- [Compacted durable evidence store](blood-port/tn10-compacted-evidence-store/README.md): actual source-window transition and 17 exact durable generations restored from compact-only storage after genuine process kill. 78 original provenance edges, 84 unique content objects and 32 bodies; active evidence footprint reduced from 699,222 to 260,124 bytes while preserving all authority boundaries.
- [Durable evidence capacity](blood-port/tn10-durable-evidence-capacity/README.md): actual previous 64-record state grows to 78 evidence records and all32 original isolated bodies; real SIGKILL at the 65th cross-pointer boundary recovers exactly. Current state readiness remains blocked.
- [Trusted pruning history gate](blood-port/pruning-trusted-history-gate/README.md): native verifies actual archival pruning selected-chain threshold and retained all-level relationships. Current genuine fixed-PoW capture lacks its declared pruning point and predecessor chain, so no trusted-history import is issued.
- [Current checkpoint import gate](blood-port/tn10-current-checkpoint-import-gate/README.md): exact configured genesis permits a typed read-only review, but actual persisted 24/32-header current evidence returns missing predecessor authority and unadopted pruning; all current writes remain disabled.
- [Actual local witness-to-node acquisition](blood-port/tn10-unified-witness-intake/README.md): separate native Blood producer serves five original captured block responses over a genuine isolated h2c P2P stream. Unified consumer contains no complete remote body bytes, independently validates each response, and durably reaches all eight exact 24-header generation commitments. Wrong route and incorrect response SHA leave disk unchanged. [Independent nine-header witness](blood-port/tn10-archive-witness-loopback/README.md) verifies eight original responses and 16 generations. These are isolated captured-fixture transfers, not public initial sync or current admission.
- [Unified native Blood node](blood-port/tn10-unified-native-node/README.md): the same executable performs runtime evidence acquisition through all 16 exact durable generations and then serves local P2P and RPC on that same state. Verified actual matching Pong, 13 exact RPC replies, real process termination with listeners open, explicit recovery and unchanged non-lifecycle bytes. Current admission and public synchronization remain blocked.
- [Daemon service binding plan](blood-port/daemon-service-binding/README.md): reuses Blood configuration parsing to normalize P2P, gRPC and optional wRPC service addresses, including connect-only limits and DNS-seeder policy. 58 isolated native CLI checks; plans only, no listener or public peer started.
- [Configured native local node](blood-port/tn10-configured-loopback-node/README.md): integrated daemon plan into the existing authenticated service; real requested socket binds, five local version-pair/ephemeral service cases and 65 exact RPC replies, actual occupied-port cleanup and crash recovery. Local-only; no public synchronization.
- [Full branch and PR reconciliation](blood-port/reviews/2026-12-27-reconciliation/README.md): 111 node PRs, 113 node branches and three Secret PRs audited at exact heads; source, overlap and independent tests separated. No port-completion percentage or current authority claim.
- [Verified archival read and wallet budget wave](blood-port/reviews/2026-12-27-wave2/README.md): native cold KIP21 proofs, generation-bound archive reconciliation, actual official offline node-query bytes, unsigned fee-budget checks and typed sequence commitments. Separate opt-in TN14 range evidence remains unauthenticated.
- [Durable diff migration](blood-port/utxo-diff-durable-migration/README.md) and [archival joint SMT store](blood-port/archive-qualified-smt-joint-store/README.md): exact native physical persistence, process-kill/restart, independent byte comparison; isolated archival/test data only.
- [SDK-style watch-only iterator](blood-port/wallet-sdk-iterator/README.md): actual unsigned archive planner reuses ordered priority/stash intake; 27 VM/native and 33 native CLI checks. No keys, signing or broadcast.
- [Budget regression](blood-port/script-budget-exhaustive-regression/README.md), [substring parity](blood-port/general-script-substring-parity/README.md), and [public P2SH template review](blood-port/unsigned-p2sh-template-review/README.md): integrated Grok regression vectors through canonical source rather than duplicate scalar runtimes.
- [Integrated native node with persistent local networking](blood-port/tn10-native-loopback-node/README.md): one executable opens the real durable lifecycle, serves both P2P and RPC, and passes isolated native v11 and official Rust v10/v11. Actual process kill while both listeners open, dirty-start refusal, explicit recovery and clean close all passed. Genesis and retained candidate evidence unchanged; public sync is not implemented.
- [Continuous historical pruning replay](blood-port/archive-continuous-pruning-replay/README.md): 282 further actual child transitions in native Blood, exact original 603 header contexts, signatures, rewards, sequence and UTXO roots; authentic archival snapshots402 (587 outputs) and602 (987 outputs). Archived skip-PoW rules are not live acceptance.
- [Runtime acquisition CLI](blood-port/tn10-native-acquisition-node/README.md): exact external source roster and message/body files, 36 separate native process checks including termination and recovery.
- [Native catalog extension](blood-port/tn10-native-catalog-extension/README.md): actual 16-generation persisted acquisition, nine original observed bodies, 298 indexed evidence records, separate-process SIGKILL/restart and read-only status. Four unresolved direct ancestors remain, zero current admission.
- [Durable full historical archive](blood-port/archive-full-durable-storage/README.md) and [opaque full-archive state evidence](blood-port/archive-full-type-state/README.md): one joint original native full replay then seven actual forward/reverse durable generations through existing 64-shard database, exact historical reorg common4447, two removed and 66 added, all restored disk rows equal verified state. Final 6,820 outputs, no current adoption.
- [Complete original 5,000-block archive replay](blood-port/archive-continuous-pruning-full/README.md): all 5,001 original header/body contexts (genesis plus 5,000), 4,680 continuous native child transitions from previously verified row320, exact independent state/sequence roots, all 22 historical pruning-reference changes, and final 6,820 UTXOs. Native tests and independent oracle passed. Retained frontier peak50 states and4 branch contexts. Historical skip-PoW fixture only; this is not current-network synchronization.
- [Scalable historical replay](blood-port/archive-continuous-pruning-scalable/README.md): 2,055 original header contexts and 1,734 continuous native transitions through row2054, five further real pruning advances, full state commitments and retained-state memory bound. Two cosmetic lint advisories are documented. Archived skip-PoW evidence only.
- [Later historical pruning continuity](blood-port/archive-continuous-pruning-later/README.md): native Blood independently replays 732 continuous child transitions through original row1052, 1,053 header contexts, and genuine pruning advances at rows855 and1052. All original UTXO and sequence commitments match. Archived skip-PoW evidence only.
- [Historical pruning advance replay](blood-port/archive-continuous-pruning-advance/README.md): 337 native continuous archival transitions and 658 original header contexts, including nonzero storage mass and first original pruning advance at row657; exact 1,096-output state. Offline archived skip-PoW only.
- [Local wallet RPC observer](blood-port/wallet-rpc-readonly/README.md): actual independent Blood gRPC client observed peer list one then zero while querying integrated node; current balance null, watch address never sent when unsynced.
- [Multi-route durable acquisition](blood-port/tn10-multiroute-context-acquisition/README.md): nine actual original captured headers, separately staged ordered routes, 16 matched independent durable generations, and cold reopen. Four missing direct predecessors, 39 higher references and one pruning reference still prevent current admission. Reconstructed route envelopes are not live peer captures.
- [Dependency-ready acquisition](blood-port/tn10-dependency-context-driver/README.md): real captured header references, ordered routed response intake, retirement and exact seven-generation persistence; missing current predecessor history still blocks admission.
- [Catalog query integration](blood-port/tn10-node-catalog-query/README.md): binds actual node lifecycle and coherent checkpoint generations, exposing separately labeled historical/observed/current-partial status; zero current consensus writes.
- [Persisted archival pruning checkpoint](blood-port/archive-pruning-checkpoint-lifecycle/README.md): exact archived UTXOs through the existing journal, native initialization/restart/rotation, and refused live activation.
- [Checkpoint catalog](blood-port/node-checkpoint-catalog/README.md): indexed evidence across 16 immutable partitions, seven exact global checkpoint generations, archive reorganizations and actual process-kill recovery. Current evidence is never active state.
- [Unsigned PSKB export and review](blood-port/wallet-unsigned-file-review/README.md): strict native unsigned transaction transport, three genuine archived export/import/review cases, six independently matched public signing preimages, 45 actual process checks. No signing, private keys, live/current draft or broadcast.
- [Wallet watch manager and unsigned draft planner](blood-port/wallet-watch-unsigned/README.md): validated max64 public watches, deterministic archival coin selection and unsigned transaction bytes independently matched, 33 native process checks. Current unsynced draft/balance unavailable; no keys or signing.
- [Maximum bounded 32-header acquisition](blood-port/tn10-unified-capture32-runtime/README.md): same frozen native executable reproduces 20 generations, 18 original isolated bodies, 216 input references, exactly 64 evidence records. A genuine 65th candidate safely refuses without changing disk; five external ancestors still absent.
- [Native wallet and address-index RPC](blood-port/tn10-wallet-index-rpc/README.md): eight official wire contracts, actual native genesis/partial state explicit no-current-index responses; separate authenticated historical index and exact paginated results over 6,816/6,820 archived UTXOs. No current balance, signing or broadcast.
- [Native watch-only wallet CLI](blood-port/wallet-readonly-cli/README.md): actual public address inspection, archived balance from authenticated disk state, and explicit unavailable current balance when node is unsynced. 25 separate native process checks, including 21 wallet commands; all read-only disk hashes unchanged, no signing or broadcasting.
- [Read-only wallet context](blood-port/wallet-readonly-context/README.md): SDK-compatible address/script, maturity and exact balance math reproduced using 1,158 authenticated historical UTXOs; no keys, signing or broadcasting.
- [Native Blood node lifecycle CLI](blood-port/tn10-native-node/README.md): one executable initializes, reopens, queries, and advances recorded evidence; 25 independent process checks include real process termination and explicit restart recovery. This is offline-only, with no public synchronization or current UTXO admission.
- [Combined P2P and RPC service](blood-port/node-genesis-dual-service/README.md): one native process runs both listeners, serves 13 exact RPC replies and observes real matching keepalive with official Rust v10/v11 requesters; five separate-process local cases passed. It still reports unsynced genesis-only state.
- [Nonlinear header authority](blood-port/tn10-nonlinear-header-authority/README.md): exact verified historical context for 321 headers, 291 multi-parent rows and independent window commitments; genuine current examples with missing ancestors remain blocked.
- [RPC transaction intake](blood-port/rpc-transaction-admission/README.md): bounded protobuf decoding, unsigned draft and deterministic historical dependency/queue evaluation; no current acceptance or signing.
- [Archive pruning startup preparation](blood-port/archive-pruning-startup-plan/README.md): exact 198 original pruning keys/values, source-bound checkpoint and restore; original archive PoW explicitly invalid for live import.
- [Startup and recovery](blood-port/tn10-node-startup/README.md): actual native process-kill/restart checks preserve authenticated genesis and partial synchronization evidence.
- [Durable synchronization progress](blood-port/tn10-sync-progress-store/README.md): exact immutable generations and crash recovery, with candidate data kept separate from accepted state.
- [Read-only node query](blood-port/tn10-node-checkpoint-query/README.md): 14 separate-process checks, 251 headers, 42 missing references, and no active state writes.
- [Mempool validation](blood-port/mempool-validation/README.md): native/VM policy, conflict and orphan handling using historical transaction evidence; no live admission.
- [Archive pruning finality](blood-port/archive-pruning-finality-authority/README.md) and [body-state authority](blood-port/archive-pruning-body-authority/README.md): 1,200 actual historical header records and an independently reconstructed 198-output snapshot for archival pruning point 206. Later header-only points remain blocked for snapshot preparation.
- [Genesis-rooted header validation](blood-port/tn10-genesis-linear-header-validator/README.md): rejects real current headers when ancestry is unavailable; no ordinary current block acceptance is claimed.
- [Authority-boundary regression audit](blood-port/tn10-node-checkpoint-query/PRIVACY-AUDIT.md): explicit compiler-enforced private helpers and constructors, external rejection probes, and repeated native/VM tests. These are bounded checks, not a general security audit or production readiness certification.

## Build and test
Use the Blood 0.0.22 toolchain and a supported native compiler (Linux verification used Clang 19.1.7). From `blood-port/core-workspace`:

```sh
export BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
blood check
blood test --engine vm
blood test --engine native
blood lint
```

Use `python3 blood-port/cli-replay/fetch_public_corpus.py` from the repository root to retrieve checksum-pinned public reference fixtures and test-oracle inputs. For an offline, reproducible setup from a local pinned Rusty Kaspa checkout, use `python3 blood-port/cli-replay/fetch_public_corpus.py --reference /path/to/rusty-kaspa`; the loader verifies every SHA-256, refuses overwriting mismatched files, and does not fall back to the network in offline reference mode. The current manifest includes 282 upstream files and one validated compatibility codec. The Rust opcode source and protobuf files are reference inputs only, never execution dependencies. See [CLI replay instructions](blood-port/cli-replay/README-v0.9.md). For corpus replay, obtain the public `testing/integration/testdata` fixtures from the [pinned upstream repository](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04). The source-only snapshot omits personal test receipts, compiler caches and compiled artifacts; the unrelated historical test receipt case is excluded. The verified private v0.9 checkpoint passed 494 tests in each of VM and native Linux, including coverage reused across packages. The updated public core passed 332/332 VM and native Linux cases, with zero lint findings. The separately published v0.10 development modules have their own verification and explicit limitations.

## Current v0.10 development modules

- [Header isolation](blood-port/block-validation/README.md): 16 VM/native tests.
- [Sampled DAA arithmetic](blood-port/daa-window/README.md): 47 VM/native tests.
- [DAG admission and snapshot replay](blood-port/dag-state-replay/README.md): 14 VM/native tests, 84 upstream fixture blocks.
- [UTXO persistence primitive](blood-port/utxo-persistence/README.md): 7 VM codec tests, 12 native tests, 24 independent image fixtures per engine, 176 simulated recovery checks.
- [Peer message stream](blood-port/peer-message-stream/README.md): 73 VM/native tests.
- [Script validation subset](blood-port/script-validation/README.md): 82 VM/native groups, 651 upstream script vectors.
- [Unsigned wallet CLI](blood-port/core-workspace/node-cli/WALLET-CLI.md): public-address inspection and draft construction only.

Further v0.10 work includes [body isolation](blood-port/block-body-validation/README.md), [DAA score/window](blood-port/daa-score-window/README.md), [virtual-chain updates](blood-port/virtual-chain-state/README.md), [UTXO revision replay](blood-port/storage-revision-replay/README.md), [header/body CLI integration](blood-port/core-workspace/node-cli/ISOLATION-CLI.md), [composed DAA validation](blood-port/daa-consensus-check/README.md), [script hash/sighash primitives](blood-port/script-crypto/README.md), and [peer sync payloads](blood-port/peer-sync-messages/README.md).

Latest integration: the native CLI now checks the header and body **of the same block**; 237 complete public Testnet-10 blocks and 576 transactions passed, with 14 incomplete API projections excluded before replay. [Reproducible 10-block fixture](blood-port/cli-replay/public-tn10-same-block/vectors.json), [batch report](blood-port/cli-replay/public-tn10-same-block/batch-replay-report.json), and [CLI smoke harness](blood-port/cli-replay/smoke_same_block.py).

Further tested modules:
- [Contextual header checks](blood-port/contextual-header-validation/README.md)
- [Pruning-point chain](blood-port/pruning-point-chain/README.md)
- [DAA cache reconstruction](blood-port/daa-cache-reconstruction/README.md)
- [Past median time window](blood-port/past-median-time-window/README.md)
- [P2P header transport](blood-port/peer-header-transport/README.md)
- [Pure Blood Schnorr/ECDSA verification](blood-port/signature-verification/README.md)
- [Write-ahead journal](blood-port/storage-journal/README.md) (1,072 simulated recovery checks)

Recent integration modules: [derived header consensus](blood-port/header-consensus-pipeline/README.md), [body wire transport](blood-port/peer-block-body-transport/README.md), [reachability intervals](blood-port/reachability-intervals/README.md), [journal-backed state replay](blood-port/journal-state-replay/README.md), [all four pinned consensus parameter profiles](blood-port/consensus-params-activation/README.md), and [transaction-context signature verification](blood-port/script-signature-context/README.md) (39/39 VM/native, including a genuine upstream signed Schnorr transaction reference). For older git-backed oracle generators, obtain a separate Rusty Kaspa reference checkout at the pinned v2.3.0 commit; the reference code is not a runtime dependency.

These are separately bounded implementations, not an integrated live node. See [full migration roadmap](blood-port/KIP1-BLOOD-ROADMAP.md) and [upstream 70-crate inventory](blood-port/upstream-crates-v2.3.0.json).

## Current checkpoint (2026-12-25 UTC)

| Working Blood-native component | Verified result and scope |
| --- | --- |
| [Combined P2P bootstrap and RPC](blood-port/node-p2p-rpc-checkpoint-loopback/README.md) | Same native Blood process retrieves and verifies four real genesis response envelopes from a local isolated official reference, then answers 14 exact RPC replies; v10 and v11 both pass. |
| [Real reference RPC](blood-port/node-rpc-rust-reference/README.md) / [genesis parity](blood-port/node-rpc-genesis-parity/README.md) | Native Blood queried an actual official reference; corrected count, DAG information and subnetwork replies match its bytes. |
| [Real relay response](blood-port/node-relay-reference-intake/README.md) | Actual local Rust reference gave known genesis relay data; exact routes, canonical identities and commitments checked. |
| [Real TN10 header bundle](blood-port/tn10-header-bundle-context/README.md) / [frontier](blood-port/tn10-frontier-scheduler/README.md) | 251 actual canonical headers passed declared-target work; 42 missing-history references identified, never transmitted to public peers. Required predecessor status, DAA/PMT and pruning authority still incomplete. |
| [Actual historical state and sequence replay](blood-port/archive-ordinary-replay-later/README.md) | 320 authentic archived states with signed transactions, rewards, exact sequence and UTXO roots; 422 final unspent outputs. Explicit custom archive skip-PoW, not live consensus. |
| [Larger signed transaction state](blood-port/historical-indexed-state-replay/README.md) | Selected genuine root-bound archival transitions, including actual nonzero storage mass and final 6,820-output state. Not all 5,001 blocks native-replayed. |
| [64-shard disk state](blood-port/archive-indexed-persistent-state/README.md) | Actual 6,820-output state and inverse, five changed shards and 59 reused; native process killed mid-staging, fresh process resumed and another independently rebuilt exact state. |
| [Current signed transaction evidence](blood-port/tn10-transaction-evidence/README.md) | 237 exact complete bodies, 576 transactions, 12 original known-input signatures and two distinct genuine multi-input transactions with exact fee and storage mass. Public producer values do not prove accepted UTXO membership. |
| [Current evidence coordinator](blood-port/tn10-node-evidence-coordinator/README.md) / [candidate storage](blood-port/node-candidate-storage/README.md) | Actual header/body/signature evidence and durable candidate recovery are integrated. Incomplete authenticated consensus and state correctly prevent every current UTXO write. |

**Current limitations:** no public-network initial sync; no non-genesis
current block admitted. Bounded fixtures and explicit offline archive
rules are not proof of mainnet compatibility. No production wallet,
mining or signing. The goal remains a complete independent implementation,
not a Rust wrapper.

### Run the native historical CLI

A clean 1,587-file public checkout at commit `5897382` independently
restored all three compressed fixture checkpoints, rebuilt the native
Blood historical CLI, and passed its eight process checks. The executable
computes the actual archival transaction, fee, reward and state/sequence
commitments without a Rust program.

```sh
bash blood-port/archive-replay-cli/build.sh /absolute/path/blood-archive-lab
/absolute/path/blood-archive-lab --offline-lab replay-first-spend
python3 blood-port/archive-replay-cli/smoke.py /absolute/path/blood-archive-lab
```

For full source regeneration, some public fixture receipts are stored
as deterministic compressed ASCII chunks to keep the repository compact.
Use the corresponding `materialize.py` instructions in each module.
These restore exact original bytes only, not production chain state.

## Earlier verified development checkpoints

The following checks are real Blood execution, with Rusty Kaspa v2.3.0 retained only as an independent reference. They do **not** establish an independently validating synced node.

| Area | Verified milestone |
| --- | --- |
| Combined block isolation | 237 complete public Testnet-10 blocks and 576 transactions, zero failures on complete records; 14 incomplete API projections excluded before replay. |
| Actual native gRPC | 6/6 native tests and 2/2 pure VM tests using pinned official Blood HTTP/2 h2c runtime; clean clone reproduced every selected upstream Git blob and test. |
| Independent processes | Separate local native Blood client/server processes: 5/5 scenarios, distinct OS PIDs, real MessageStream handshakes and terminal statuses. Real independently implemented Rusty Kaspa v2.3.0 local peer also verified on protocol versions 10 and 11; public sync remains unverified. |
| Genesis and initial state | 29/29 VM/native; TN10/devnet/simnet empty commitment verified; mainnet historical checkpoint explicitly requires authenticated import. First-child archival checks 46/46 VM/native under pinned custom historical parameters, not live-network admission. |
| UTXO commitments and persistence | Exact MuHash3072 roots, typed consensus serialization, durable journal, imported snapshot review, root-mismatch refusal, crash recovery and reversible state checkpoints. |
| Linked state replay | 11/11 native and 10/10 default-VM selected tests; two genuine upstream historical signatures, second spends first output, 3 independently predicted MuHash commitments and exact reversible net diff. Combined two-signature VM test is explicitly resource-limited. |
| Cryptographic scripts | Pure public Schnorr/ECDSA verification, genuine signed single-input context, genuine upstream 2-of-4 P2SH Schnorr native verification, bounded v1 and covenant context. Two distinct genuine current signed multi-input transactions pass native signature and exact fee/storage-mass checks from verified public producer-output evidence. Accepted UTXO membership and genuine signed v1 positives remain outstanding. |
| DAG/pruning | Integrated moving-root intervals with future-covering set, historical/synthetic independent ancestry checks, canonical local snapshot restore and safe pruning, proof structure and actual per-level derived GHOSTDAG with archived PoW checks. MLS comparison/full proof authentication and real pruning imports remain unverified. |

### Actual local Rust reference interoperability

The [mixed-reference test](blood-port/peer-rust-reference-loopback/README.md) verifies an official checksum-pinned Rusty Kaspa v2.3.0 executable and native Blood client in a new network namespace with only loopback. Both v11 and v10 negotiated the expected TN10 flow and returned exact nonces; both independently launched processes closed successfully. This is **2/2 actual mixed implementation handshake/keepalive tests**, not public network synchronization, consensus admission, or a Rust runtime dependency. The Rust binary is only a local verification reference and is not shipped. All implementation code remains Blood.

Detailed source-specific scopes and reproducible checks live in each relevant module README. Local-only peer tests do not open public peer connections. All examples use public or synthetic fixtures; no production keys or wallet custody.

## Configured archival daemon and receipt-qualified RPC (2026-12-27)

The isolated archival daemon now has a configured cold boot, dual P2P/RPC status service, exact listener rebind after interruption, and a configured caller. The native boot verifies its stored generation before readiness and refuses stale markers. The independent restart harness exercised six processes over five rounds including actual SIGKILL, SIGTERM and bounded normal exit; the source-bound caller ran against independently rebuilt boot daemons. See [boot](blood-port/archive-configured-cold-boot/README.md), [status](blood-port/archive-configured-cold-status/README.md), [restart](blood-port/archive-configured-cold-status-restart/README.md), and [caller](blood-port/archive-configured-cold-caller/README.md).

The separate receipt-qualified archival RPC lanes add exact original-schema dispatch, reward and color responses, bounded pipe backpressure and cancellation recovery. The independent root review describes which builds were fresh and which retained source-bound binaries were re-executed: [review](blood-port/reviews/2026-12-27-native-rpc-wave9/README.md). No live current-network authority, production state mutation, or public sync is granted.

## Roadmap
1. Extend bounded GHOSTDAG and reachability into consensus and persistent state.
2. Match proof of work, DAA, mass, scripts, UTXO state and acceptance against independent Rust reference fixtures.
3. Implement peer transport and initial block download; verify a mixed Rust/Blood Testnet-10 network.
4. Add local CLI/RPC, fault and restart testing, and independent security review.

Original Kaspa reference algorithms and test data retain upstream ISC attribution (see LICENSE). This is an independent experimental port, not an official Kaspa release.

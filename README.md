# Blood Kaspa

An experimental independent implementation of the Kaspa protocol in Blood, tracking Rusty Kaspa v2.3.0 (commit `2607c4629fe3eddad4e957247c6955358fc96e04`).

**Not a live node or production wallet.** The current v0.9 checkpoint is an offline compatibility prototype. No peer connections, sync, mainnet operation, key custody or transaction signing. The goal is an independently validating Blood-native node, following [Kaspa's KIP-1 migration approach](https://github.com/kaspanet/kips/blob/master/kip-0001.md).

## Build and test
Use the Blood 0.0.22 toolchain and a supported native compiler (Linux verification used Clang 19.1.7). From `blood-port/core-workspace`:

```sh
export BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
blood check
blood test --engine vm
blood test --engine native
blood lint
```

Use `python3 blood-port/cli-replay/fetch_public_corpus.py` from the repository root to retrieve checksum-pinned public reference fixtures and test-oracle inputs. The Rust opcode source and protobuf files are reference inputs only, never execution dependencies. See [CLI replay instructions](blood-port/cli-replay/README-v0.9.md). For corpus replay, obtain the public `testing/integration/testdata` fixtures from the [pinned upstream repository](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04). The source-only snapshot omits personal test receipts, compiler caches and compiled artifacts; the unrelated historical test receipt case is excluded. The verified private v0.9 checkpoint passed 494 tests in each of VM and native Linux, including coverage reused across packages. The updated public core passed 332/332 VM and native Linux cases, with zero lint findings. The separately published v0.10 development modules have their own verification and explicit limitations.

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

## Latest verified development checkpoints

The following checks are real Blood execution, with Rusty Kaspa v2.3.0 retained only as an independent reference. They do **not** establish an independently validating synced node.

| Area | Verified milestone |
| --- | --- |
| Combined block isolation | 237 complete public Testnet-10 blocks and 576 transactions, zero failures on complete records; 14 incomplete API projections excluded before replay. |
| Actual native gRPC | 6/6 native tests and 2/2 pure VM tests using pinned official Blood HTTP/2 h2c runtime; clean clone reproduced every selected upstream Git blob and test. |
| Independent processes | Separate local native Blood client/server processes: 5/5 scenarios, distinct OS PIDs, real MessageStream handshakes and terminal statuses. Real independently implemented Rusty Kaspa v2.3.0 local peer also verified on protocol versions 10 and 11; public sync remains unverified. |
| Genesis and initial state | 29/29 VM/native; TN10/devnet/simnet empty commitment verified; mainnet historical checkpoint explicitly requires authenticated import. First-child archival checks 46/46 VM/native under pinned custom historical parameters, not live-network admission. |
| UTXO commitments and persistence | Exact MuHash3072 roots, typed consensus serialization, durable journal, imported snapshot review, root-mismatch refusal, crash recovery and reversible state checkpoints. |
| Linked state replay | 11/11 native and 10/10 default-VM selected tests; two genuine upstream historical signatures, second spends first output, 3 independently predicted MuHash commitments and exact reversible net diff. Combined two-signature VM test is explicitly resource-limited. |
| Cryptographic scripts | Pure public Schnorr/ECDSA verification, genuine signed single-input context, genuine upstream 2-of-4 P2SH Schnorr native verification, bounded v1 and covenant context. Genuine signed v1 and fully signed multi-input standard positives remain outstanding. |
| DAG/pruning | Integrated moving-root intervals with future-covering set, historical/synthetic independent ancestry checks, canonical local snapshot restore and safe pruning, proof structure and actual per-level derived GHOSTDAG with archived PoW checks. MLS comparison/full proof authentication and real pruning imports remain unverified. |

### Actual local Rust reference interoperability

The [mixed-reference test](blood-port/peer-rust-reference-loopback/README.md) verifies an official checksum-pinned Rusty Kaspa v2.3.0 executable and native Blood client in a new network namespace with only loopback. Both v11 and v10 negotiated the expected TN10 flow and returned exact nonces; both independently launched processes closed successfully. This is **2/2 actual mixed implementation handshake/keepalive tests**, not public network synchronization, consensus admission, or a Rust runtime dependency. The Rust binary is only a local verification reference and is not shipped. All implementation code remains Blood.

Detailed source-specific scopes and reproducible checks live in each relevant module README. Local-only peer tests do not open public peer connections. All examples use public or synthetic fixtures; no production keys or wallet custody.

## Roadmap
1. Extend bounded GHOSTDAG and reachability into consensus and persistent state.
2. Match proof of work, DAA, mass, scripts, UTXO state and acceptance against independent Rust reference fixtures.
3. Implement peer transport and initial block download; verify a mixed Rust/Blood Testnet-10 network.
4. Add local CLI/RPC, fault and restart testing, and independent security review.

Original Kaspa reference algorithms and test data retain upstream ISC attribution (see LICENSE). This is an independent experimental port, not an official Kaspa release.

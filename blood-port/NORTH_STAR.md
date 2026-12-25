# BLOOD-KASPA — North Star

Our goal is to rewrite **Kaspa itself in the Blood programming language**, following the same principle as Kaspa's earlier Go-to-Rust migration. The implementation must remain Kaspa: the same network, consensus rules, blockDAG, transaction formats, and native KAS/tKAS. No new chain, coin, forked consensus, mock network, wrapper around Rust, or SDK-only wallet is the end goal.

## Definition of done

One independent native Blood node can start from an empty, appropriately provisioned local data directory, connect to genuine Kaspa Testnet 10 peers, acquire and independently validate the chain's headers, proof of work, GHOSTDAG, DAA, ordering, transactions, scripts, covenants, commitment and UTXO state, persist and recover it, and serve compatible P2P and RPC. The full wallet and local services are also implemented in Blood, with independently audited cryptography and user-controlled signing. Testnet interoperability and correct state across peers and restarts must be demonstrated before any claim of replacement. Mainnet readiness is a later audited milestone, never assumed from offline tests.

## How we build it

- Use pinned official Rusty Kaspa v2.3.0 (commit `2607c4629fe3eddad4e957247c6955358fc96e04`) as the protocol reference, not the final runtime. Compare actual compiled reference code, known valid and invalid fixtures, and Blood VM/native execution. Follow the staged consensus-first interoperability approach documented in KIP-1 and `KIP1-BLOOD-ROADMAP.md`.
- Port the whole core stack: codecs, cryptography, consensus and DAG, UTXO and storage/pruning, P2P/IBD/relay, mempool, RPC/indexing, wallet/CLI, tests, performance and reliability. Temporary reference adapters and source translation are allowed as verification scaffolding, never passed off as native Blood implementation.
- Integrate already tested components into the actual Blood node. Prefer a small meaningful independently verified step over disconnected demos, duplicate modules, or a large untested rewrite.
- Every worker reads this file and latest main before implementation. Define a bounded deliverable, exact upstream source, passing/failing parity tests, integration boundary, and remaining limitations. Keep changes independently reviewable; do not overwrite main or claim work that was not executed. Preserve public data vs fixture vs live-state provenance.
- Fail closed on missing ancestry, unverified pruning/UTXO state, malformed data, and unsynced wallets; never manufacture zero balances, fake live data, or accepted consensus. Secure resource caps, isolation, and dependency checks matter. No unapproved public network writes, mainnet, funds or private keys. Testnet signing and broadcast need separate explicit approval; no secrets in agents, repos, logs or archives.

## Current truth

Merged PR #1 added compiler, reachability, header/UTXO parity, storage and peer codec foundations. The existing native Blood node has demonstrated bounded acquisition, isolated loopback P2P/RPC and restart recovery, not public synchronization. The next milestone is to integrate these into the real runtime and prove the next authority gate. The North Star never changes just because a narrower milestone passes.

## Additional compatibility target: Testnet 14

Testnet 10 remains the baseline for the stable v2.3.0 protocol. Track Kaspa's genuine experimental Testnet 14 separately, beginning with official prerelease `v2.3.0-tn14.1` at `e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff` (December 25, 2026). TN14 has separate genesis, network suffix, block version 3, QuHash UTXO commitments and always-on post-quantum activation. Implement a separately pinned Blood profile and verify the new consensus/cryptographic rules independently before interoperability. Never mix TN10 and TN14 genesis, commitment schemes, node identities, data directories, or activation assumptions. TN14 support is not mainnet activation, and reference implementations remain test oracles only.

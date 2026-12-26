# Blood Kaspa progress scorecard

This checkpoint is **measured against Rusty Kaspa v2.3.0**, commit `2607c4629fe3eddad4e957247c6955358fc96e04`. It does not establish a full port percentage.

## Observed inventory at `d3bb0df`

- Original inventory: **1,049 Rust files**, 71 Cargo manifests.
- Published repo: **3,911 tracked files**, **1,629 Blood source/test files**, **1,455 distinct Blood contents**.
- Verified public reference corpus: **236 pinned files**, including **218 Rust source files**.
- Ivy’s reported **35/100** has a verified arithmetic basis and documented rubric in [PR #4](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/4). All 32 public source/receipt blobs independently match, but this is a retrospective engineering estimate, not a certified overall percentage. Nine later points depend on unpublished local packages. See the [review](blood-port/reviews/pr4-ivy-scorecard-audit.md) and [proposed 65 remaining gates](PORT-GATES.json).

The count of Rust reference pins is not port coverage. Blood file counts include tests and repeated package-local source. The full rewrite completion percentage remains unknown until a fixed upstream behavior inventory is mapped and deduplicated.

## Verified behavior and remaining gaps

| Domain | Current evidence status | Evidence | Remaining gate |
|---|---|---|---|
| crypto/encoding | verified bounded parity | 10,268 historical headers, 15,280 transaction records and 10,268 Merkle commitments; public known-answer hashes/signatures  | Full corpus and audited runtime |
| header and body isolation | verified bounded parity | 251 current-captured fixed-target PoW headers; 237 complete header/body pairs [4b7c0ac](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/4b7c0ac) | All current contextual admission rules |
| DAG and reachability | verified archived replay | 84 original DAG fixtures; compiled original virtual/parent/finality comparisons [38028fb](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/38028fb) [0cd7ccb](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/0cd7ccb) | Full concurrent current protocol state |
| DAA/PMT | verified archived differential | 5000 original contextual samples; 290061 sample refs [abff2ab](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/abff2ab) [e0dfec0](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/e0dfec0) | Current proof-rooted complete context |
| UTXO and rewards | verified historical full replay | 4680 accepted child transitions through original 5000; 6820 final UTXOs [0cd7ccb](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/0cd7ccb) [1aafe4a](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/1aafe4a) | Independent current chain validation |
| pruning/SMT | verified historical parity | 1185 typed original records and two snapshots, compact insufficient-work guards [68d213a](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/68d213a) [2a8d932](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/2a8d932) | Authenticated current predecessor pruning point and sync |
| script, covenant, signature | verified bounded parity | Genuine original linked signed transactions and multisig, script vectors [889120d](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/889120d) [0cd7ccb](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/0cd7ccb) | Complete script activation coverage, audit |
| durable storage | verified historical integration | Actual crash recovery joint UTXO/chain pointer 203→422→203, GC exact [1aafe4a](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/1aafe4a) [dca43a6](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/dca43a6) | General unbounded scalable production store |
| P2P protocol | verified local interoperability | Blood↔official Rust v10/v11 local handshake, keepalive, genesis proof [4b7c0ac](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/4b7c0ac) [1fc6ba3](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/1fc6ba3) | Public network connection and lifecycle |
| peer discovery/reconnect | verified isolated integration | 13 actual discovery streams, 8 actual reconnects; no public peers [68d213a](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/68d213a) [e0dfec0](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/e0dfec0) | Durable discovery/process restart integration and public peer policy |
| block acquisition/IBD | verified bounded historical integration | 108 remote body acquisition; original phase rejection for missing ancestor depth [0589594](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/0589594) [02836ac](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/02836ac) [68d213a](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/68d213a) | Real current proof/ancestor/source authority, live Testnet-10 sync |
| mempool | verified bounded original parity | Expiration, replacement, signed dependent orphan promotion and archival query [e0dfec0](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/e0dfec0) [dca43a6](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/dca43a6) [a409823](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/a409823) | General live fully validated mempool |
| RPC and index | verified local archival subset | Historical header/chain replies match exact Kaspa serialization; current refused [dca43a6](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/dca43a6) [a409823](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/a409823) | Complete RPC/notifications and current state |
| CLI/daemon | verified local subset | Blood-native executable, replay, isolated HTTP/2 service [4b7c0ac](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/4b7c0ac) [1aafe4a](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/1aafe4a) | Single production-capable syncing daemon |
| wallet | verified read-only subset | Watch-only, public address derivation, unsigned PSKB; no keys [2f19f76](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/2f19f76) | Complete audited wallet custody/signing |
| mining protocol | verified offline subset | Read-only template and priority policy; no actual mining [2a8d932](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/2a8d932) [e0dfec0](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/e0dfec0) | Complete protocol integration; separately authorized safe validation |
| platform/performance | not fully verified | Native Linux results and many VM tests; no comprehensive same-machine throughput comparison  | Windows/macOS builds, measured memory/SSD/throughput, stress and fuzz |
| release/security | not ready | Source-only receipts and independent comparisons; fail closed on absent authority  | Security audit, reproducible release and operational readiness |

## Required progress reporting

For every newly reported assignment, include the exact upstream path/symbol(s), Blood implementation path(s), source commit and proof level: drafted, VM-tested, native-tested, independent original parity, integrated isolated test, complete verified current behavior. Mark scope, skipped tests, and blockers. Report the numerator and frozen denominator for each level separately. A single behavior appearing in multiple packages counts once. Do not imply a completed node or live sync from isolated historical fixtures. The architect will reconcile Ivy's 35/100 calculation against this inventory after she posts her evidence.

See [reporting protocol](REPORTING.md) and the existing `blood-port/PORT-ROADMAP.md`.

## Ivy's weighted estimate — reviewed, not certified

| Domain | Weight | Ivy's estimated credit | Remaining |
|---|---:|---:|---:|
| Fundamentals | 15 | 5 | 10 |
| Consensus | 25 | 11 | 14 |
| Durability | 15 | 8 | 7 |
| P2P and sync | 15 | 10 | 5 |
| RPC/indexes | 10 | 1 | 9 |
| Wallet/mining/CLI | 10 | 0 | 10 |
| Operations/release/security | 10 | 0 | 10 |
| Total | 100 | 35 | 65 |

Do not add separate agent scores. This proposed register moves from estimate to individually reproducible gates. The full independent-node readiness score is still unknown.

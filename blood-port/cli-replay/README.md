# bloodkaspad 0.8.0-dev - native offline consensus laboratory

This is the first actual executable entry point for the experimental Blood port, written in Blood, not a shell wrapper or a Rust proxy. It **cannot start a live network node**. It does not bind sockets, open a database, sync, mine, sign, broadcast or serve RPC. It deliberately refuses unsupported live-start commands. The pinned reference is Rusty Kaspa v2.3.0 and Blood compiler 0.0.22.

## Native Linux x86_64: from the root of this ZIP

```sh
./bin/bloodkaspad --version
./bin/bloodkaspad --status
./bin/bloodkaspad --testnet --netsuffix=10 --offline-selftest
python3 blood-port/cli-replay/smoke_cli.py bin/bloodkaspad
python3 blood-port/cli-replay/replay_go_headers.py bin/bloodkaspad
```

The ELF binary is built and tested on Debian 13 x86-64 with Clang 19.1.7. It is not a Windows .exe, no native Windows execution or WSL playback is asserted. A compatible Linux/WSL environment may run it; actual local compatibility must be checked. Do not start an existing node or touch any wallet, no mainnet support. Some ZIP extractors remove executable permission; if necessary in an authorized Linux shell, use `chmod +x bin/bloodkaspad`.

Source build from `blood-port/core-workspace` using verified compiler/native linker:
```sh
export BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
blood check
blood test --engine vm
blood test --engine native
blood lint
mkdir -p ../../bin
blood build kaspa.nodecli.main -o ../../bin/bloodkaspad
```

CLI accepts bounded canonical header preimage hex and expected public hash on one command, or a batch via stdin (one hex preimage and expected hash separated by exactly one space, maximum 20,000 records and 64 KiB decoded preimage per line). Independently hashes through the real Blood header package, not from a mock. The replay script adapts historical Go-origin fixture JSON into the canonical preimage independently with Python, checks the published fixture digest with Python hashlib, then verifies every record through the compiled Blood CLI. These are offline public hash checks, not actual PoW validation or accepted DAG/UTXO state replay; the fixtures have custom consensus parameters including skip-PoW.

## Verified

- 233/233 actual core-workspace VM tests, 233/233 compiled native Linux; check and zero lint. 205 reused v0.7 workspace cases + 22 reused header parser cases + 6 new CLI unit tests.
- 15 actual native CLI smoke checks (including refusing mainnet/live start, malformed length, empty batch and altered hash).
- 10,268 header digest records in the original three Go-reference datasets retained by Rusty Kaspa v2.3.0 (10,265 non-genesis blocks and three genesis records). All matched in native Blood and independent Python. No blockchain state-transition proof.
- Binary SHA256 54d2bfda0c538910718639b2bbf6e7f9e8e6b37b6da0a7d36b517e9ba6eb1313. Logs in blood-port/verification-v0.8-*.log.

Next compatibility gate: actual reachability/GHOSTDAG expected-fixture replay and accepted block/transaction state, then storage, isolated testnet P2P/RPC, and initial block download. Historical roadmap in KIP1-BLOOD-ROADMAP.md.

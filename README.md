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

See [CLI replay instructions](blood-port/cli-replay/README-v0.9.md). For corpus replay, obtain the public `testing/integration/testdata` fixtures from the [pinned upstream repository](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04). The source-only snapshot omits private test receipts, compiler caches and compiled artifacts; the unrelated historical test receipt case is excluded. The verified private v0.9 checkpoint passed 494 tests in each of VM and native Linux, including coverage reused across packages. The public snapshot has not yet been independently rerun.

## Roadmap
1. Extend bounded GHOSTDAG and reachability into consensus and persistent state.
2. Match proof of work, DAA, mass, scripts, UTXO state and acceptance against independent Rust reference fixtures.
3. Implement peer transport and initial block download; verify a mixed Rust/Blood Testnet-10 network.
4. Add local CLI/RPC, fault and restart testing, and independent security review.

Original Kaspa reference algorithms and test data retain upstream ISC attribution (see LICENSE). This is an independent experimental port, not an official Kaspa release.

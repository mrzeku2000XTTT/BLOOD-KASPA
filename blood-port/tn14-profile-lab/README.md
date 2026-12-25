# Kaspa Testnet 14 bootstrap identity (Blood, offline)

This is an additive, opt-in profile for **Kaspa's experimental Testnet 14**, not a fork of the network, a complete TN14 node, or a change to TN10. Source is the [official prerelease v2.3.0-tn14.1](https://github.com/kaspanet/rusty-kaspa/releases/tag/v2.3.0-tn14.1), pinned at [e14645c](https://github.com/kaspanet/rusty-kaspa/tree/e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff). No Rust node, Rust SDK, network service or fixture oracle runs inside the Blood function.

## What the Blood code establishes

Given the prefixed name, suffix, advertised genesis ID, and canonical header **hash preimage** (not arbitrary P2P wire bytes), `identify` returns a network identity only if the entire 182-byte header parses and reproduces the pinned ID. It reuses the repo's Blood parser and hash implementation rather than copying either. The fixed preimage length is checked before parsing. Header body/coinbase validation, current chain state, peers and ordinary block validity are outside its contract.

| Field | TN14 at this revision |
|---|---|
| RPC-prefixed name / suffix | kaspa-testnet-14 / 14 |
| Genesis ID | e57e61e05713a0c6a91e09caf97d43659a3e8e422db73135f4be4d75f2f3a842 |
| Genesis header version / ordinary header version | 0 / 3 |
| Genesis timestamp (ms) | 1796860800000 |
| Target rate | 10 blocks/second, not a live measurement |
| Initial commitment | EMPTY_QUHASH, not TN10's EMPTY_MUHASH |
| PQ activation | Always on in this profile |
| Default P2P port / seed | 16811 / n-testnet-14.kaspa.ws (not contacted) |

The genesis inherits version, bits and DAA score from TESTNET_GENESIS. The normal version-3 requirement does **not** mean changing the fixed genesis to version 3. The upstream source and Blood reject confusing those cases.

## Verification and reproduction

Blood 0.0.22: **13/13 VM and 13/13 native**, including the exact TN14 header, a complete valid TN10 header presented as TN14, a wrong genesis ID, mutations in eleven header fields, bad or ambiguous names, mismatched suffix and malformed length. Source fixtures and independent Python reconstruction match the published genesis. This is not a compiled Rust comparison against an ordinary TN14 block and does not check propagation, PoW or synchronization.

From this directory in a complete checkout (native Blood needs its normal C/LLVM tools in PATH):

    python3 run_tests.py /absolute/path/to/blood vm
    python3 run_tests.py /absolute/path/to/blood native

To recheck source provenance, download the four paths in `reference.json` at the exact pinned revision. In one local folder, name them `genesis.rs`, `params.rs`, `network.rs`, `quhash.rs` (the last corresponds to crypto/quhash/src/lib.rs). Then run:

    python3 verify_sources.py /path/to/pinned-sources

This opt-in verifier only reads local files unless `--generate` is explicitly supplied. It checks all four full-file SHA-256 values and extracts actual genesis fields, resolves inherited values and the commitment constant, rebuilds the canonical bytes and independently hashes them using the Python standard library. It also checks pinned policy constants against the upstream source. No node access is required.

## Before enabling ordinary TN14 blocks

1. Wire the verified identity into explicit profile selection, handshake and data-directory lock; test that a TN10 database cannot open as TN14. TN14 and TN10 share the **kaspatest** address prefix and default testnet RPC ports (16210/17210/18210); an address prefix or RPC port alone does not establish network identity. Use separate data directories and noncolliding loopback RPC ports for simultaneous reference nodes.
2. Use a native Blood implementation of the TN14 commitment state machine (including ordered mergeset updates, nonempty/drained queues and restoration after restart), with pinned upstream vectors. The EMPTY_QUHASH constant here is only the genesis input, **not** full QuHash verification or a way to replay a TN10 database.
3. Prove transaction script parity using the pinned engine's pre-/post-PQ vectors, enabled opcodes and costs, including [SPHINCS+, WOTS+C and transaction sighash test coverage](https://github.com/kaspanet/rusty-kaspa/blob/e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff/crypto/txscript/src/lib.rs). PQ enabled does not mean this wallet implements PQ signing. No keys or transactions were used here.
4. Compare ordinary real TN14 block/body and resultant state with independently synchronized Rust on the same network, on a suitably provisioned host. Prove native peer sync, recoverable state and agreement on the head before claiming a Blood node runs TN14. No live network health, mining, faucet, TKAS bridge, balance or public peer operation was tested.

Pinned reference does not implement a general scheduled switch between commitment regimes: the source handles always/never, rejecting a scheduled PQ activation. Treat this as a parallel testnet target, not a TN10 upgrade or a mainnet activation.

# TN10/TN14 read-only network isolation, native Blood

An additive configuration and RPC identity gate, pinned to Kaspa [v2.3.0-tn14.1](https://github.com/kaspanet/rusty-kaspa/releases/tag/v2.3.0-tn14.1) commit e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff. It leaves the existing TN10 runtime and TN14 bootstrap profile untouched.

## Exact behavior

1. `select` requires explicit suffix, name, PQ activation, commitment scheme and ordinary version. TN10 is Never/MuHash/v2 and TN14 is Always/QuHash/v3. Unknown/scheduled activation, cross-network policy and ambiguous network names are rejected.
2. `bind_directory` requires fixed, distinct logical directory leaf names `kaspa-testnet-10` and `kaspa-testnet-14` plus a canonical 46-byte schema/version/network/genesis marker. Missing, altered or cross-network markers and aliases like traversal paths fail.
3. `observe` uses the existing wallet RPC's actual empty read-only request encoder. It checks raw response envelopes against the pinned message IDs/fields; bare `GetCurrentNetwork` gives only `testnet`, whereas `GetServerInfo` gives the full `testnet-10` or `testnet-14`. Both must agree with the explicitly selected profile, and a supplied full genesis preimage must independently match the official profile's pinned hash. TN14 calls the unchanged `kaspa.tn14_profile.identify`; TN10 uses the existing canonical Blood header parser/hash.
4. `watch_only` calls the existing read-only wallet's `valid_watch` address codec; the same canonical `kaspatest` address is valid under both already-bound profiles. A successful RPC/marker/genesis consistency check is never live balance or sync authority.

Default gRPC 16210, borsh 17210 and JSON 18210 are shared across testnets, while P2P default differs (16211 vs 16811). An address prefix and a port are not profile selectors. Select explicit distinct actual RPC listen ports if running both reference nodes on one host. This adapter performs no listen, dial, discovery, file IO or other external operation.

## Evidence and use

- 18/18 Blood VM and 18/18 native tests; genuine published genesis inputs, independently generated 20 wire/config fixtures, and strict malformed-response controls. Seven official full-file SHA-256 source digests and facts verified by `verify_sources.py` (see `source-receipt.json` for file paths). No live RPC responses or Rust daemon execution here.
- Native CLI executable, 2 exact JSON plans and 5 refusal cases proven. Offline config inspection, not a node startup command.
- The offline runner stages unchanged header/parser, address, TN14 profile, and existing read-only wallet RPC protocol sources under a small declared Blood workspace. RPC transport entry and network capabilities are intentionally absent. The manifest for that isolated protocol-only package is generated locally by the runner.

From this directory with Blood 0.0.22 and native compiler tools on PATH:

    python3 make_fixtures.py
    python3 run_tests.py /absolute/path/to/blood vm
    python3 run_tests.py /absolute/path/to/blood native

The native runner checks the actual executable invocations `--testnet --netsuffix=10 --pq=never --network-inspect` and `--testnet --netsuffix=14 --pq=always --network-inspect`. The JSON result reports `balance:null`, not a guessed balance.

To replay source verification, obtain the files listed in `source-receipt.json` from the exact pinned revision, placing them under their indicated local filenames, then run `python3 verify_sources.py /path/to/pinned-sources`. No downloader runs automatically.

## Integration boundary

Logical directory names/markers are not a filesystem lock, verified directory contents, symlink protection or a physical no-follow open. The caller still must atomically create and verify the marker in a distinct trusted directory handle, prevent aliased paths, bind the database to that handle and keep exclusive lock ownership. Do not treat a copied valid marker as authentic stored chain state.

The RPC gate recognizes consistent fields and a public genesis. A malicious endpoint can replay public data; no connection authentication, node history, script/commitment rules, sync or balance evidence is established. An ordinary endpoint with only a type or port is refused. Neither raw RPC transport nor running-node profile selection is replaced by this package. Future integration must keep TN10/TN14 data paths, active database authorities, and wallet UTXO evidence separate, including actual cross-profile database-open and symlink negatives. No signing, keys, public peers or funds are involved.

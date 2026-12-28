# Network id

Pinned Rusty Kaspa v2.3.0 `NetworkId` in `consensus/core/src/network.rs`
at `2607c4629fe3eddad4e957247c6955358fc96e04`.

A name is `mainnet`, `devnet`, `simnet`, or `testnet` plus a decimal suffix.
The type match is case-insensitive. `testnet` without a suffix is none.
`testnet-10-x` is none. `mainnet-7` is accepted. The stored form is 6 bytes:
type, suffix flag, and a little-endian suffix. Type 0 is mainnet, 1 is
testnet, 2 is devnet, and 3 is simnet.

P2P ports are 16111, 16211 for testnet suffix 10, 16311 for testnet suffix
12, 16411 for any other testnet suffix, 16611 for devnet, and 16511 for
simnet. RPC ports are 16110, 16210, 16610, and 16510.

`kaspa-testnet-10` is accepted. `KASPA-mainnet` is none.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

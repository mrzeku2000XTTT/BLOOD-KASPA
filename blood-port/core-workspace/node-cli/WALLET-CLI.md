# Offline wallet CLI milestone (v0.10 development)

`bloodkaspad wallet-inspect <testnet-public-address>` checks the public address checksum and prints its version and standard script.

`bloodkaspad wallet-draft <owner> <txid> <index> <utxo-sompi> <daa> <recipient> <payment-sompi> <fee-sompi> <fee-cap>` emits an unsigned SafeJSON transaction draft with contextual storage mass. It accepts caller-supplied **unverified** UTXO facts, assumes a non-coinbase non-covenant v0 P2PK input, computes a standard owner script and returns change to the owner. No live UTXO lookup, balance, key custody, signing, broadcasting or real-wallet functionality is implemented. The kaspatest prefix alone is not a network identity proof.

Build from `blood-port/core-workspace` with Blood 0.0.22 and native compiler:
```sh
blood build kaspa.nodecli.main -o bloodkaspad
./bloodkaspad --help
```

Verified v0.10 private development workspace: 331/331 VM and native Linux tests, zero lint, 6 native CLI checks (valid synthetic draft and address; invalid address, fee and outpoint rejection; mainnet refusal). The public source excludes one private receipt test, so its expected test count is one lower. Synthetic draft was unsigned, outputs 999000000 sompi for a 1000000000 sompi source, storage mass 3004. These are offline results, not network acceptance.

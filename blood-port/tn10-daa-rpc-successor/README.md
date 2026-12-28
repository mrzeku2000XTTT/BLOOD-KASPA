# Versioned DAA RPC successor

This directory is the opt-in owner of the tested GetDaaScoreTimestampEstimate 1096 to 1097 handler. It does not replace the canonical lab, the parity package, or the rust-reference pins.

Canonical paths stay at their historical bytes:

- `node-grpc-readonly-loopback` package pin `2825f76266c3eca337b8dc02fcdf53ce1055417c151b545899312ebb0a02bdc2`
- protocol `e992ae76cf8fd6f19310bc3605b2f1d8bc9046176659d2f7c06a287a0c1165ee`
- `node-rpc-genesis-parity` package pin `89516261789e7f15eafe74b4e17aa48816fe95dc6c39bce5ce0345f2664ef309`
- `node-rpc-rust-reference` package pin `b3fc18d6e07222428313cb77a14954088e61ab5bff49e253f2c9560487975482`

Those pins are what `tn10-native-loopback-node`, `node-genesis-dual-service`, `node-p2p-rpc-checkpoint-loopback`, and `receipt-qualified-index-rpc` already require. This directory does not edit their receipts.

The successor protocol is `a8660ef821ccf91625ca0bb6a0b60bd23fbc03848d86bc4708392ac8d490e93b`. `tn10-daa-configured-stage` is the only configured consumer. It keeps the 4096-byte cap, GetBlock 1025, the idle pre-peer gate, the historical `.Fs` and `kaspa_txcodec` dependencies, and adds only `kaspa_coinbase_reward` on the staged rpc-lab package.

`SOURCE-SELECTOR.txt` is the public old/new map. `select_source.py` checks that map, the frozen reader pins, and that the configured ledger still hashes to `38fa77375ddd04838fba647f9938d986eb2f6f848df16ecf5eeef8480fa597ee`.

The configured listener was not started from this directory. This is not a live sync claim.

```sh
python3 select_source.py
```

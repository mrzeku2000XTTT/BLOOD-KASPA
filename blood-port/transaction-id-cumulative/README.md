# TransactionID cumulative absorption

Pinned Rusty Kaspa v2.3.0 `TransactionID` in `crypto/hashes/src/hashers.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`, test `test_vectors`.

The absorber is BLAKE2b-256 keyed by the 13 ASCII bytes `TransactionID`. Chunks are written in order and the absorber is not reset. Each finalize is the hash of every byte absorbed so far: empty; one byte `0x01`; the 32 bytes `05c77e2c4720528b7ad92b30347028d1b4538be748308830a8e285073c04a0cd`; 64 bytes of `0x2a`; 8 bytes of `0x00`. The digests are `e5f65efda0894d2b0590c2e9e46e9acc03032f505a1522f5e8c78c5ec70b1d9c`, `aea52cf5e5a13da13a52dd69abd636eb1b0f86e58bc1dda6b17886b94593415a`, `a50a2f87bdce075740189e9e23907ae22b5addbd875ccb70c116811b1fa5fb18`, `0db7a485f7013a346a8f7f5caf73d52ca3c3b5ee101ad8753adedd4235b7236b`, and `2afc9c855854b0a6e94a722c3451d0cdfc8c11748b78ef65b9786f87b48d0d07`. Hashing only the last chunk does not match the last digest.

This is not a transaction id parser, not a signer, and not `kaspa.merkle`. Other hash domains are not this package. `current_adoption_allowed` and `live_sync_enabled` stay false.

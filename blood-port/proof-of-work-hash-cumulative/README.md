# ProofOfWorkHash cumulative absorption

Pinned Rusty Kaspa v2.3.0 `ProofOfWorkHash` in `crypto/hashes/src/hashers.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`. This is the blake2b domain, not `pow_hashers.rs`.

The absorber is BLAKE2b-256 keyed by the 15 ASCII bytes `ProofOfWorkHash`. Chunks are written in order and the absorber is not reset. Each finalize is the hash of every byte absorbed so far: empty; one byte `0x01`; the 32 bytes `05c77e2c4720528b7ad92b30347028d1b4538be748308830a8e285073c04a0cd`; 64 bytes of `0x2a`; 8 bytes of `0x00`. The digests are `811320908fee1ec62100566801f5866cfa5f5344e39e4fde4b1130337c63394f`, `a5ca804716eb9fb06e3ea762f97f6e5e7800fad7707111299367d1c76292b0db`, `012671e6516808f080db5d2b0918deec1645dd08f864e24210c6cbe06b06bd69`, `af00ce27a00737571210d822e72d5a764980bd12f50634c2b0f058ae803949b5`, and `1162d12da7373c6b9ae97f5faee3a2b240168a9da6ea8a0b328f54c95ddef815`. Hashing only the last chunk does not match the last digest.

This is not cSHAKE and not the heavy-hash matrix. Other hash domains are not this package. `current_adoption_allowed` and `live_sync_enabled` stay false.

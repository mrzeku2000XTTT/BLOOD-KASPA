# SeqCommitMinerPayloadLeaf cumulative absorption

Pinned Rusty Kaspa v2.3.0 `SeqCommitMinerPayloadLeaf` in `crypto/hashes/src/hashers.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`. This is the keyed BLAKE3 domain. It is not a sequence-commit engine.

The absorber is BLAKE3 keyed by the 25 ASCII bytes `SeqCommitMinerPayloadLeaf` right-padded with zero bytes to 32. `std.crypto` has no keyed BLAKE3, so finalize uses `std.hash.blake3_keyed`. One chunk is enough because the pinned vector is 105 bytes, below the 1024-byte chunk size. Chunks are written in order and the absorber is not reset. Each finalize is the hash of every byte absorbed so far: empty; one byte `0x01`; the 32 bytes `05c77e2c4720528b7ad92b30347028d1b4538be748308830a8e285073c04a0cd`; 64 bytes of `0x2a`; 8 bytes of `0x00`. The digests are `1f53866c878ac122fe24c45ae3dd7931d9d045559f53ee64512aabf9dc1a0892`, `4f0987631ad1a5a7b47c44309fc9690a5a1bab2351807d1282c6dabe1b06b235`, `5dd4ed4f4a7fbc7054ec04df67f2acc8db259ca045614cb5390f6dc1b5a8275f`, `fd4f1c71ecdff8ac4448a4ebccc540e6f30705c214ea62944bd41498e0409ed7`, and `b870bed32130d2e8a9697b4f205d9c9ddc26d4adcb5cf9df666acea8f071bb44`. Hashing only the last chunk does not match the last digest.

This is not a sequence-commit engine. Other hash domains are not this package. `current_adoption_allowed` and `live_sync_enabled` stay false.

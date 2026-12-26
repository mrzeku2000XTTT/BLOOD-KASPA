# SeqCommitActiveCollapsedNode cumulative absorption

Pinned Rusty Kaspa v2.3.0 `SeqCommitActiveCollapsedNode` in `crypto/hashes/src/hashers.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`. This is the keyed BLAKE3 domain. It is not a sequence-commit engine.

The absorber is BLAKE3 keyed by the 28 ASCII bytes `SeqCommitActiveCollapsedNode` right-padded with zero bytes to 32. The domain length is 28. The last domain byte is `e` (101). Key bytes from index 28 are zero. `std.crypto` has no keyed BLAKE3, so finalize uses `std.hash.blake3_keyed`. One chunk is enough because the pinned vector is 105 bytes, below the 1024-byte chunk size. Chunks are written in order and the absorber is not reset. Each finalize is the hash of every byte absorbed so far: empty; one byte `0x01`; the 32 bytes `05c77e2c4720528b7ad92b30347028d1b4538be748308830a8e285073c04a0cd`; 64 bytes of `0x2a`; 8 bytes of `0x00`. The digests are `4e7eddeb55cb8ed57c5e6b8864cd26e8c8482814ae5c3a48f5dcfe385c18224c`, `4719565d410eaad96895344500d06e4ca8c9f5dd7e78805e22598e37fcd5bb14`, `f4e8dbf45ba3429f402308150db17b1f802acdbea643870b6415cc59588a2ea9`, `496d56cfec8428d221f343b812c38cbf2c093bdab9ef352024127068ef0b5f57`, and `3cd331cb3053f7c67901f935ba9e302eb4f1753982e45a73a60791c93e6e9de5`. Hashing only the last chunk does not match the last digest.

These five digests are the same keyed construction as hashers.rs, computed by the one-chunk oracle that reproduced the official ActiveLeaf vectors. They were not a separate published test_blake3_vectors row.

This is not a sequence-commit engine. Other hash domains are not this package. `current_adoption_allowed` and `live_sync_enabled` stay false.

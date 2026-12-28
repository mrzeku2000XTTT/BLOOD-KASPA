# SeqCommitActivityRoot cumulative absorption

Pinned Rusty Kaspa v2.3.0 keyed BLAKE3 domain `SeqCommitActivityRoot` from `crypto/hashes/src/hashers.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`. This package is the domain absorber. It is not `activity_root_hash` of two children and it is not a sequence-commit engine.

The absorber is BLAKE3 keyed by the 21 ASCII bytes `SeqCommitActivityRoot` right-padded with zero bytes to 32. `std.crypto` has no keyed BLAKE3, so finalize uses `std.hash.blake3_keyed`. One chunk is enough because the vector is 105 bytes, below the 1024-byte chunk size. Chunks are written in order and the absorber is not reset. Each finalize is the hash of every byte absorbed so far: empty; one byte `0x01`; the 32 bytes `05c77e2c4720528b7ad92b30347028d1b4538be748308830a8e285073c04a0cd`; 64 bytes of `0x2a`; 8 bytes of `0x00`. The digests are `4b815fb4ad19af112c6c89e8ed3d2ad48a5aac22b1a07beee3086be2cad21faa`, `ecd7246eb6cd088d937c77cda14e0611579c4ebdadb55abd4be07a9eb10bb38b`, `e1a4568f479ea5e0282c6a44d09ebcb7630434d51290acef25e1f08894435d7c`, `f6ddc3e959265c47994a1127f09e18d60d79879d54ab9616faae11013200311e`, and `1b1e5e102528c595f158b234da6a560e17e36991948e7167b5ae568015510af1`. Hashing only the last chunk does not match the last digest.

`test_blake3_vectors` in that file stops before this domain. These five digests use the same one-chunk keyed construction that reproduced the official `SeqCommitActiveLeaf` vectors, with this domain swapped in. They are not a second published row from that test function.

`current_adoption_allowed` and `live_sync_enabled` stay false.

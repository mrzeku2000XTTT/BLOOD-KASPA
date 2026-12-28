# SeqCommitmentMerkleBranchHash cumulative absorption

Pinned Rusty Kaspa v2.3.0 `blake3_hasher!` domain `SeqCommitmentMerkleBranchHash` in `crypto/hashes/src/hashers.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`. The struct name there is `SeqCommitMerkleBranch`. This package is the domain absorber. It is not the two-child branch function already used by sequence commit, and it is not BLAKE2b `MerkleBranchHash`.

The absorber is BLAKE3 keyed by the 29 ASCII bytes `SeqCommitmentMerkleBranchHash` right-padded with zero bytes to 32. `std.crypto` has no keyed BLAKE3, so finalize uses `std.hash.blake3_keyed`. One chunk is enough because the vector is 105 bytes, below the 1024-byte chunk size. Chunks are written in order and the absorber is not reset. Each finalize is the hash of every byte absorbed so far: empty; one byte `0x01`; the 32 bytes `05c77e2c4720528b7ad92b30347028d1b4538be748308830a8e285073c04a0cd`; 64 bytes of `0x2a`; 8 bytes of `0x00`. The digests are `aa626aee33604814b2290e358d804995abbe27ccd662b12ccff540724c782913`, `75d0151aeb8440705899604b4ac80c09a41ba9efa2d30c10b8f58e22f7087f1d`, `c069bbcbe8de4476b93c144720270a2d76e14c078056f807dbd82296bc337867`, `bc2f8150c170d30fbecff003970ba9e33d682786c4ccb566d610ee0dc6548457`, and `1495ce15e923d5e6ae54520a1d5ef3f52df375b4249036e3810dfee958df9e8e`. Hashing only the last chunk does not match the last digest.

`test_blake3_vectors` in that file does not publish a row for this domain. These five digests use the same one-chunk keyed construction that reproduced the official `SeqCommitActiveLeaf` vectors, with this domain swapped in.

This is not a sequence-commit engine. `current_adoption_allowed` and `live_sync_enabled` stay false.

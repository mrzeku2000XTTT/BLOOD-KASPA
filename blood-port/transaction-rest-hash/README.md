# TransactionRest cumulative absorption

Pinned Rusty Kaspa v2.3.0 `TransactionRest` in `crypto/hashes/src/hashers.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`. This is the keyed BLAKE3 domain. It is not a transaction signer.

The absorber is BLAKE3 keyed by the 15 ASCII bytes `TransactionRest` right-padded with zero bytes to 32. The domain length is 15. The last domain byte is `t` (116). Key bytes from index 15 are zero. `std.crypto` has no keyed BLAKE3, so finalize uses `std.hash.blake3_keyed`. One chunk is enough because the pinned vector is 105 bytes, below the 1024-byte chunk size. Chunks are written in order and the absorber is not reset. Each finalize is the hash of every byte absorbed so far: empty; one byte `0x01`; the 32 bytes `05c77e2c4720528b7ad92b30347028d1b4538be748308830a8e285073c04a0cd`; 64 bytes of `0x2a`; 8 bytes of `0x00`. The digests are `e8c4f7fa0cefc52a1a9ee85ae419d3d0ea7096654600f95e03f747b944d213bb`, `dbb1d4a8393810085e483ccaa56f8263dbefb7a207d5cbcd8bf71cd8af37c3b3`, `13b058525ef470363692f6a862c4c665bd307b50ab10e5ca02922312dd7e1b61`, `8b8616e4a6385f469354ef8361c81740ef3d61fb1dce17a2e457483067f81ca8`, and `88c1607cec24c4de3df0e80c090d06a480fbbafb5ead2d6db21f6128e7099c18`. Hashing only the last chunk does not match the last digest.

These five digests are the same keyed construction as hashers.rs, computed by the one-chunk oracle that reproduced the official ActiveLeaf vectors. They were not a separate published test_blake3_vectors row.

This is not a transaction signer. Other hash domains are not this package. `current_adoption_allowed` and `live_sync_enabled` stay false.

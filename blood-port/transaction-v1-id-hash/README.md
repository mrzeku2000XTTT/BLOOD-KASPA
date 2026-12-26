# TransactionV1Id cumulative absorption

Pinned Rusty Kaspa v2.3.0 `TransactionV1Id` in `crypto/hashes/src/hashers.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`. This is the keyed BLAKE3 domain. It is not a transaction id signer.

The absorber is BLAKE3 keyed by the 15 ASCII bytes `TransactionV1Id` right-padded with zero bytes to 32. The domain length is 15. The last domain byte is `d` (100). Key bytes from index 15 are zero. `std.crypto` has no keyed BLAKE3, so finalize uses `std.hash.blake3_keyed`. One chunk is enough because the pinned vector is 105 bytes, below the 1024-byte chunk size. Chunks are written in order and the absorber is not reset. Each finalize is the hash of every byte absorbed so far: empty; one byte `0x01`; the 32 bytes `05c77e2c4720528b7ad92b30347028d1b4538be748308830a8e285073c04a0cd`; 64 bytes of `0x2a`; 8 bytes of `0x00`. The digests are `b1eb604985a3ef185660ccd8e089d53011e049b390a50c12b22b8e8cca61fc3f`, `2c743b49e98d4180564e558d96f88491086a6a7e11065bbd8d9def786aabe015`, `4f19204df4cb683f5a77d58c00a5092baca6c4ad4e50f7fec1aceeb27dc94e38`, `f9f75d5dda5b3d5fd0491ae566508c296438093c8aaa8ef02888c5a6aa2ac0e8`, and `7f68a4eef11a91b666a35863142e733ea5e14cc5c8d37c1cf76a747252775a05`. Hashing only the last chunk does not match the last digest.

These digests are the same one-chunk keyed construction that reproduced the official ActiveLeaf vectors. They were not a separate published test_blake3_vectors row.

This is not a transaction id signer. Other hash domains are not this package. `current_adoption_allowed` and `live_sync_enabled` stay false.

# BlockHash cumulative absorption

Pinned Rusty Kaspa v2.3.0 `BlockHash` in `crypto/hashes/src/hashers.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`, test `test_vectors`.

The absorber is BLAKE2b-256 keyed by the 9 ASCII bytes `BlockHash`. Chunks are written in order and the absorber is not reset. Each finalize is the hash of every byte absorbed so far: empty; one byte `0x01`; the 32 bytes `05c77e2c4720528b7ad92b30347028d1b4538be748308830a8e285073c04a0cd`; 64 bytes of `0x2a`; 8 bytes of `0x00`. The digests are `a80b6aa20f20b15ebabe2b1949527f78a257594a732e774de637d85e6973a768`, `5643023add641f9421187b8c9aa3c6c73227d5ec34131c61a08d35b43e7e4b65`, `4dc3bf72045431e46f8839a7d390898f27c887fddd8637149bfb70f732f04334`, `15d7648e69023dca65c949a61ea166192049f449c604523494813873b19918a7`, and `3ac41af8385ea5d902ce6d47f509b7accc9c631f1d57a719d777874467f6d877`. Hashing only the last chunk does not match the last digest.

This is not a header parser and not a block id of a real header. Other hash domains are not this package. `current_adoption_allowed` and `live_sync_enabled` stay false.

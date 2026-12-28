# TransactionHash cumulative absorption

Pinned Rusty Kaspa v2.3.0 `TransactionHash` in `crypto/hashes/src/hashers.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`, test `test_vectors`.

The absorber is BLAKE2b-256 keyed by the 15 ASCII bytes `TransactionHash`. Chunks are written in order and the absorber is not reset. Each finalize is the hash of every byte absorbed so far: empty; one byte `0x01`; the 32 bytes `05c77e2c4720528b7ad92b30347028d1b4538be748308830a8e285073c04a0cd`; 64 bytes of `0x2a`; 8 bytes of `0x00`. The digests are `50272a9e37c728026f93d0eda6ab4467f627338b879076483c88d291193cb3bf`, `f9bf7e04c712621a0f4bb75d763f9ef5f73af6c438fd15b80744393bc96398ad`, `8e791f3edcc92b71b8de2778efbc4666ee5bd146acbe8723a55bca26b022b0e0`, `a6dab1a3088548c62d13a082fa28e870fdbbe51adcd8c364e2ea37e473c04d81`, and `3b79b78b967233843ad30f707b165eb3d6a91af8338076be8755c46a963c3d1d`. Hashing only the last chunk does not match the last digest.

This is not a transaction parser, not a signer, and not `kaspa.merkle`. Other hash domains are not this package. `current_adoption_allowed` and `live_sync_enabled` stay false.

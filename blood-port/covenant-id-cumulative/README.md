# CovenantID cumulative absorption

Pinned Rusty Kaspa v2.3.0 `CovenantID` in `crypto/hashes/src/hashers.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`. This is the blake2b domain. It is not a covenant signer.

The absorber is BLAKE2b-256 keyed by the 10 ASCII bytes `CovenantID`. Chunks are written in order and the absorber is not reset. Each finalize is the hash of every byte absorbed so far: empty; one byte `0x01`; the 32 bytes `05c77e2c4720528b7ad92b30347028d1b4538be748308830a8e285073c04a0cd`; 64 bytes of `0x2a`; 8 bytes of `0x00`. The digests are `1b4c5cba58c1058a0c05ce97047bf7b5b43a7195d2af1d1532ee90e986c6bf13`, `d10bf68a3a5ef86ff1286ee07e7ded934af9f79f187de8b582c5913882d61d8c`, `094613bfa0bd35e870a0dc455c06b4cdec36789fa9509f87646119af27212d67`, `12f821534aabafedf63be6d5865622bdf4cad9f5dce2879d0d311683846b2a8a`, and `8fa12596f8783dcee543e78af047158f5e2493ed7d7d22cfd4d2e5457566a98e`. Hashing only the last chunk does not match the last digest.

This is not cSHAKE and not the heavy-hash matrix. Other hash domains are not this package. `current_adoption_allowed` and `live_sync_enabled` stay false.

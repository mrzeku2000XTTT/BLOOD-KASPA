# Blood Kaspa Consensus Lab — header hash preimage

**Offline deterministic codec prototype only.** This is a pure Blood implementation of the sequence of bytes passed to Kaspa's block-header hash. It is not a network wire serializer, compressed-parent parser, cryptographic implementation, mining routine, or validated consensus node. It never opens a network endpoint, creates keys, signs or submits transactions. No mainnet or testnet operations. Genesis constants of four networks are static public test vectors, not network configuration.

## Provenance
Official Rusty Kaspa v2.3.0 commit 2607c4629fe3eddad4e957247c6955358fc96e04. Primary references:
- https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/hashing/header.rs
- https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/hashing/mod.rs
- https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/header.rs
- https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/config/genesis.rs
- https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/crypto/muhash/src/lib.rs
- https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/crypto/hashes/src/hashers.rs

## Scope and verification
`Header` takes expanded parent level counts and concatenated 32-byte hashes in caller-provided order, not the Rust compressed representation. It checks width constraints and the upstream expanded parent cap (255 levels; at most 522240 hashes). It emits the exact canonical sequences: u16 version, LE u64 level count, LE u64 count for each level and hash bytes, three root/commitment hashes, LE timestamp/bits/nonce/DAA score/blue score, length of minimally encoded unsigned 192-bit big-endian blue work and those bytes, pruning-point hash. `preimage_override` supports explicit nonce/time without changing the source fields. Cached header hash is not included. This implementation does **not** perform hash computation in Blood; malformed format tests do not imply full header validity tests.

`fixtures/generate.py` reads immutable official source using Git (not working tree edits). Its independent CPython struct.pack and hashlib keyed BLAKE2b-256 oracle verifies all four published genesis hashes exactly, giving four positive byte fixtures with externally anchored hashes, plus an official Rust unit-test input and two synthetic boundary fixtures. Those latter three expected bytes and digests are independent Python-derived, not outputs from an executed Rust compiler. Also tests four negative malformed representations. The Blood tests assert equality of every byte, not only digest or length.

Test with official verified Blood v0.0.22:
```sh
blood --version
blood test --engine vm
blood check
blood lint
```

To regenerate independent expected bytes from a clone with official v2.3.0 tag:
```sh
python fixtures/generate.py /path/to/rusty-kaspa
```

No SDK binary, official source clone, compiler binary or install script bundled. Next milestone: real pinned non-genesis headers captured read-only from TN10 and an independently executed official reference hash, then careful hash verification implementation with independent conformance/security checks. No production release claim.

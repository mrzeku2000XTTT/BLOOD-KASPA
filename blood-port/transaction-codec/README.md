# Kaspa Blood public transaction hashing lab

Same Kaspa transaction hash/ID protocol; no new chain. Pure Blood v0.0.22 implementation of the pinned Rusty Kaspa v2.3.0 transaction preimage and digest subset. All inputs are public synthetic vectors, no secrets or signing.

The bounded v0/v1 encoder is carried forward from the previous transaction lab, rejecting all covenant-bound outputs, unsupported versions, oversized arrays/byte fields and malformed fixed-width identifiers. The full transaction hash for v0/v1 and v0 ID are keyed BLAKE2b-256 with upstream fixed public domain separators. V1 ID is keyed BLAKE3 of the concatenated 32-byte payload and rest digests, each using its own fixed public domain separator. BLAKE3 supports empty, full/partial blocks, full/partial chunks and canonical binary trees, bounded to 1 MiB input. The private helper is used in tests to verify public standard vectors, never for secret cryptographic keys. Public digest wrappers only expose the Kaspa domain separators.

No txscript verification, covenant encodings, P2P wire codec, sighash, key generation, signing, UTXO validation, stateful consensus, or actual transactions. No production security claims. Blood is pre-alpha, VM tests are not proof of native behavior; any future security-critical protocol requires independent audits and differential testing against pinned Rust across arbitrary data.

## Run tests
From the lab source directory, use the verified Blood v0.0.22 toolchain:
```
blood test --engine vm
blood check
blood lint
```

The tests are source-contained. Regenerating hash tests optionally requires Python blake3==1.0.8 with the separately pinned official wheel identified in the verification receipt. No Python dependency is used by the Blood implementation. Generator reads the checked-in official BLAKE3 test vectors and earlier static upstream Rust fixture manifests.

## Sources
- https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/hashing/tx.rs
- https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/crypto/hashes/src/hashers.rs
- https://www.rfc-editor.org/rfc/rfc7693 (BLAKE2b)
- https://github.com/BLAKE3-team/BLAKE3/tree/1.8.2/test_vectors (public official test-vector source)
- https://github.com/BLAKE3-team/BLAKE3-specs/blob/master/blake3.pdf
- https://pypi.org/project/blake3/1.0.8/ (offline independent reference oracle)

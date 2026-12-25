# Blood Kaspa hash lab — offline public header fixtures

This implements **pure Blood, fixed public-domain-key BLAKE2b-256** for Kaspa block-header hashes. It is not an audited cryptographic library. Do not use it to generate, store or handle wallet keys, passwords or signatures. The fixed ASCII key `BlockHash` is a public protocol domain separator, not a secret key. No networking, mining, nonce search, PoW checking, consensus, wallet or broadcast logic.

## Source and algorithm

- Official Kaspa v2.3.0 commit `2607c4629fe3eddad4e957247c6955358fc96e04`, [domain hash implementation](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/crypto/hashes/src/hashers.rs), [header serialization](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/hashing/header.rs), [genesis hashes](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/config/genesis.rs).
- Algorithm [RFC 7693](https://www.rfc-editor.org/rfc/rfc7693.html), BLAKE2b sequential mode, 32-byte output, 9-byte public domain key, 128-byte padded key block, 12 rounds, modular 64-bit G additions and correct terminal block flag. High counter word zero because input is explicitly bounded to 18 MiB (above the prior encoder's maximum preimage length).
- `header.blood` is the independently verified preimage encoder from the prior milestone. The public `header_hash` and `header_hash_override` functions compose its bytes with the new hash routine.

## Reproduce fixtures and tests

Pin official Blood v0.0.22. No dependencies or capabilities. No third-party binaries bundled.

```sh
blood --version
blood test --engine vm
blood check
blood lint
```

Golden hashes are independent of the Blood implementation. CPython stdlib `hashlib.blake2b(data,digest_size=32,key=b'BlockHash')` generated the boundary tests (0,1,9,127,128,129,255,256,257,1024 bytes), specifically exercising padded key, exact message block, and multiple blocks. Header fixtures have four independently verified published genesis hashes extracted from the pinned Kaspa source, one official Rust input with digest computed by independent Python, and two synthetic boundary inputs. No Rust compiler execution is claimed. The source generator asserts pin, uses git show to obtain exact official constants, and validates four expected genesis digests. To regenerate:

```sh
python fixtures/generate-header-vectors.py /path/to/rusty-kaspa
python fixtures/generate-hash-tests.py
```

Neither correctness on these finite fixtures nor static compiler checks establish security, constant-time behavior, PoW support, network interoperability, full consensus validity, or production readiness. Native and WASM execution require independent validation beyond the VM suite.

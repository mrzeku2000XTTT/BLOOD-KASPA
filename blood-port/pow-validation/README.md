# Kaspa public header proof check — Blood 0.0.22

Pure Blood implementation of the bounded public proof-digest validation path
from the pinned Rusty Kaspa 2.3.0 source. It validates one **already supplied**
header and that header's claimed block identity and compact target. It does
not generate headers, search for nonces, mine, broadcast, or connect to a
network. A pass is not a claim of full block validity.

## API and bounds

`kaspa.pow_validation.check_claimed_header(h: kaspa.header.Header, claimed_id: Vec<u8>) -> Option<ProofResult>`

- Header representation and bounded expanded-parent encoding are reused
  verbatim from the v0.8 header parser; target decoding from v0.6's bounded
  compact codec. They are separate local source copies, not new independent
  implementations: Blood requires local path dependencies to live in a common
  workspace. No other existing package is changed.
- Require exactly 32 identity bytes in canonical hash byte order and verify
  the header's actual BLAKE2b-256 BlockHash domain digest against them. This
  rejects incomplete header projections from the archived per-hash REST
  endpoint rather than treating those partial records as genuine headers.
- Compute the pre-PoW hash with the timestamp and nonce both zeroed. Use the
  original timestamp and nonce exactly as supplied. The proof calculation
  implements the reference's two specialized cSHAKE256 calls using its
  initialized states and a pure Blood Keccak-f[1600] permutation; the 64×64
  nibble matrix uses the pinned generator and the reference f64 pivot/rank
  rule (epsilon 1e-9). Perform the matrix transform and compare the final
  256-bit little-endian digest to the declared target, inclusively.
- On success returns `Some(ProofResult { pre_pow, pow_le, passed })`; all
  digest fields hold exact 32-byte results. `passed=false` denotes proof above
  declared target. None denotes missing/malformed header identity/shape or
  unsupported bounds, including zero target, exponent >34, zero matrix seed
  or inability to generate a full-rank matrix in 8 tries.
- Reference matrix generation retries without bound; this validation package
  deliberately stops after eight matrices and returns None. All five captured
  actual headers required only one iteration. This is a bounded offline
  interface, not an alternative consensus rule. The zero-target rejection
  and rejection of malformed exponents are explicit guard policies, not a
  claim to reproduce every exceptional Rust behavior.
- Empty parent-level list has no special genesis bypass here; it returns None
  after identity check. The pinned higher-level Rust routine gives genesis
  separate handling, which this primitive does not implement.
- We do NOT check that the declared compact target equals the expected target
  from DAA, known network maximum target or known block level. We do not
  verify ancestor availability, header rule activation, timestamps, pruning,
  sequence commitments, transaction/body validation, chain state or full
  consensus. Invalid block admission must never be inferred from merely
  meeting a self-declared target.

## Provenance

Pinned source commit `2607c4629fe3eddad4e957247c6955358fc96e04`:
[PoW state and comparison](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/pow/src/lib.rs),
[matrix and published test vector](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/pow/src/matrix.rs),
[generator](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/pow/src/xoshiro.rs),
[domain initial states](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/crypto/hashes/src/pow_hashers.rs),
[header hashing](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/hashing/header.rs).
Keccak-f[1600] and cSHAKE definition: [FIPS 202](https://doi.org/10.6028/NIST.FIPS.202),
[SP 800-185](https://doi.org/10.6028/NIST.SP.800-185).

## Verification and reproduction

The independently implemented Python generator uses hashlib BLAKE2b, a
separately written matrix/rank reference, and the already installed Nettle
system library's SHA3 permutation with generic SP800-185 framing. It does
NOT use the Blood permutation or the pinned initialized-state numbers as an
oracle. It reproduces the NIST public cSHAKE256 example's first 32 bytes and
the literal Rust heavy-hash matrix fixture. It authenticates all complete
archived headers against their original hash IDs before testing fixed proofs.
One predetermined negative timestamp variant retains the exact original
nonce and tests a false proof; no searching for test successes.

Generated tests already contain complete source vectors, no Python or Nettle
runtime dependency. To regenerate in the supplied archive layout, use Python
3 and installed libnettle (with `nettle_sha3_permute`); no package download or
network is needed:

```sh
python3 generate.py --check
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
blood check
blood lint
blood test --engine vm
blood test --engine native
```

Native tests require supported compiler toolchain. See VERIFICATION.md for
the actual tested configuration and results. A compiled independent Rust
differential run, rank edge case analysis, architecture and WASM comparisons,
and full block validation remain future gates. Blood is pre-alpha; finite VM
and native tests do not certify production cryptographic reliability.

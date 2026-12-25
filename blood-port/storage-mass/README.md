# Contextual storage mass — v0.6 offline port

Pinned reference: Rusty Kaspa v2.3.0, commit 2607c4629fe3eddad4e957247c6955358fc96e04, `consensus/core/src/mass/mod.rs` (`utxo_plurality`, `calc_storage_mass`) and `consensus/core/src/constants.rs`.

The real Blood implementation computes the storage plurality from script byte length and covenant-ID presence, and KIP-9 contextual storage mass for bounded input/output cell arrays. It uses the upstream harmonic/relaxed and arithmetic branches, integer division, guarded products, checked output accumulation and saturating input subtraction. It exposes the pinned storage parameter and maximum consensus sompi. The separate older wallet review uses a conservative 28.7B KAS policy cap; upstream MAX_SOMPI is 29B KAS. Do not conflate the policy cap with consensus.

Scope: at most 128 inputs/outputs, script lengths ≤1,000,000 bytes, cell plurality ≤10,001, nonzero amounts, total input/output <= pinned MAX_SOMPI; empty non-coinbase lists rejected. These are lab guardrails rather than upstream consensus limits. Coinbase short-circuits to zero like the upstream function. The function is not a transaction validator, fee estimator, covenant validator, nor a full mass calculator (compute/transient remain outstanding). It does not check UTXO existence, spend authority, output conservation or script validity; those are separate transaction validation gates.

Verification: actual checksum-pinned Blood 0.0.22, 62/62 VM tests, compiler check passed, zero lint findings. 52 vector tests, including pinned upstream arithmetic/harmonic examples, archived v0.5 amount fixture (10,000), pluralities and seeded cases; 10 boundary/rejection tests. The Python generator is an independent integer oracle translated from the upstream formula; the Rust executable was not compiled or executed for this new module. Native backend not rerun. No keys, network or transfers.

Reproduce offline: `blood test --engine vm`, `blood check`, `blood lint`. `python generate_vectors.py` regenerates deterministic test sources; not needed to run Blood tests. Preserve ISC license and attribution.

# TN10 legacy covenant transaction signature-hash context

Bounded v0 populated transaction review using the real previous-output script, amount, ordered input index, transaction fields and covenant group. This module derives the legacy Schnorr/ECDSA signature hashes and canonical preimage, plus a separate local evidence pin that includes spent-output covenant metadata. It does not sign, authorize a spend, or accept a current input.

The pinned Rust v2.3.0 legacy consensus signature hash does not independently serialize the spent-output covenant ID; the separate context pin distinguishes changed group membership even when the consensus digest is unchanged. Six valid signature hash modes, both input indices, view order, missing/ambiguous previous-output evidence, wrong mode/index, and the original public archived signature are exercised. The historical archive's non-TN10 configuration and skip-PoW setting never establish current testnet authority. The captured current TN10 input remains unresolved.

Run with the full blood-port tree and sibling modules in place:

    python3 verify.py --upstream /path/to/pinned/kaspa-v2.3.0 --native

Blood 0.0.22, Rust 1.95.0, Clang/LLD and OpenSSL are used. The verifier checks exact reference/dependency files and compiles original upstream Rust hash methods into an independent isolated oracle. Its transaction structs/hash primitives are adapted only for the bounded harness, not a full Kaspa executable. No keys, signing, network, state write or current authority.

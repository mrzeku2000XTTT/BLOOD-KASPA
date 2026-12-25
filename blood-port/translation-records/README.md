# Rust-to-Blood record constructor translator

This experiment ports the **two pure associated constructors** on Kaspa's `SmtReadBounds`. The first preserves explicitly supplied min/target values even if their ordering is unusual. The second computes the active-read lower bound by subtracting the inactivity threshold with saturation at zero. It does not translate the SMT, database, store, pruning algorithm, node, or networking. There is no network access, signer, or asset handling.

## Actual source and subset
The CLI hashes the entire unchanged upstream `consensus/smt-store/src/processor.rs` (official Kaspa v2.3.0, commit `2607c4629fe3eddad4e957247c6955358fc96e04`, file SHA-256 `25ebb900e4456c8007422ade85a319f8b14615b1d133b64172ab844d83d7cca4`). Only then does it extract the reviewed declaration and its inherent impl. It tokenizes and parses this slice to a typed AST rather than storing Blood source templates for these two function bodies. The interval is source-pinned intentionally; a new upstream change requires review.

The subset supports a single plain public all-`u64` record, known derive list, pure public const constructors, scalar arguments, a returned `Self` record literal with named or shorthand initializers, and chained u64 saturating subtraction. It checks duplicate and missing fields and parameters, refuses undeclared arguments and unconsumed tokens, and fails on unrelated Rust or unsupported methods. Only the supported value-copy behavior is lowered; it does not generate Rust's Debug, PartialEq or Eq traits. Names are prefixed in the output to avoid target keyword collisions. Field expressions are pure; the emitter normalizes their order to the declaration order. Generated code is not a general ABI, consensus engine, or drop-in Rust compiler.

## Verification

From the fork root, with Python 3, Rust 1.95.0, and Blood 0.0.22 already on PATH:

```sh
bash blood-port/translation-records/test.sh
# Optional second execution engine (requires working Blood native clang/lld):
NATIVE=1 bash blood-port/translation-records/test.sh
```

Alternatively pass absolute executable paths in RUSTC and BLOOD. The runner regenerates source byte for byte into a throwaway directory and compiles the **unmodified extracted Rust declarations** into an oracle binary. That binary calls both actual methods across a 10×10 boundary grid including u64::MAX, then 64 deterministic pseudorandom pairs. Its 164 rows must exactly match the included `reference.csv`; they generate 164 Blood tests with four expected-field comparisons apiece. This compares actual behavior without reimplementing the expected Rust arithmetic in Python. Invalid-source parser unit tests are separate. All compiler caches are outside the checkout. No write or network access upstream is needed.

## Use alongside BLOOD-KASPA

The separate public Blood-only project does not contain the upstream Rust tree. If this standalone developer tool is integrated there, set `KASPA_UPSTREAM=/path/to/pinned/rusty-kaspa` before running the entrypoint. The digest check still pins the exact source. No production API or storage engine needs to change. This complements rather than replaces the existing active-sequence-state behavioral coverage.

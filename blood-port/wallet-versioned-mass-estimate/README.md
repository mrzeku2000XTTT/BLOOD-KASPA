# Versioned wallet SDK mass and serialized-size estimation

Blood-native, source-only offline arithmetic for the original Rusty
Kaspa v2.3.0 SDK ([2607c4629fe3eddad4e957247c6955358fc96e04](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04)).
The previous watch-only wallet verifies a narrow v0, one-signature
estimate. This package implements original downstream SDK estimates for
bounded v0/v1 mixed existing/empty script lengths and minimum-signature
counts, without generating dummy signatures, keys, or a transaction.

* **Two distinct original estimates:** full unsigned-consensus transaction
  mass pads **only empty** signature scripts by 66×max(1,minimum signatures);
  the incremental SDK input-size helper **always** adds the padding to
  the input length. They are not interchangeable for partially signed or
  otherwise nonempty inputs. Includes exact 94-byte blank overhead,
  52-byte v0 / 54-byte v1 input overhead, payload, output script public
  key length and version mass, 34-byte covenant output overhead,
  v0 Sigops ×1000 / v1 Budget ×100, and 4×size transient units.
  These are the original estimated size proxies, not actual P2P or
  canonical hash-preimage byte lengths. Supplied witness lengths are
  never content-verified; no dummy signature arrays allocated in Blood.
* Reuses exact original prior-verified contextual storage formula
  with script plurality and covenant presence. Inputs are supplied
  descriptors, not authenticated UTXOs. Reports the SDK's older
  generator approximation (raw amount harmonic and input-count
  arithmetic mean), which upstream explicitly warns is inconsistent
  and unsuitable as a substitute for the exact contextual mass.
* Current-pinned TN10/mainnet cofactor profile compute/storage500000,
  transient1000000. Exact binary64 original normalization (ceil of
  transient×0.5, storage through binary64 rounding). Standard
  transaction mass includes storage; the **minimum relay fee** heuristic
  does not, using only normalized noncontextual mass plus specified
  additional mass. Original 100 sompi per gram clamp to MAX_SOMPI.
  The original wallet dust heuristic, which is not mempool dust
  rejection, distinguishes covenant output serialized size. This is a
  sizing/fee heuristic only, not a current fee quote or transaction
  validity. Additional-mass overflow is a checked explicit refusal
  rather than the original unsafe unchecked fee multiplication.

## Concrete independent comparisons

18 synthetic versioned-size cases, all 13 independent returned numeric
outputs and each per-output dust result compared in Blood and original
Rust.
- Mixed v0 empty + existing 23-byte witness, minimum signatures3:
  full size471 versus incremental669 (198-byte additional estimate),
  full compute3831 versus incremental4029.
- v1 budget65535 with covenant/payload adds exact signed-size/compute
  components, full compute6554288; no fabricated signature.
- Minimum0 clamps to one; minimum65535 handled as lengths-only, without
  huge allocation. One-byte script is already nonempty. No-output
  ordinary mass remains0. Input/output amounts, versions and commit
  tags, covenant version and unchecked fee multiplication bounds refuse.
- Covenant plurality example exact storage39900, legacy generator
  approximation9900; normalized standard39900 versus relay mass671
  (fee67100). Two-input harmonic-relaxed example exact0 but generator
  approximation1111. Another large storage case exact10200999999999889,
  original binary64 normalized10200999999999888. Dust thresholds and
  additional relay mass, fee cap tested.
- The SDK reference is actual compiled original `calc_unsigned_consensus_transaction_masses`
  clone-and-pad routine, original incremental blank/payload/input/output
  arithmetic, exact storage and older generator helpers, relay fee,
  dust, consensus serialized-size and mass/cofactor methods, and exact
  original commitment conversions. Rust's original clone internally
  resizes empty scripts with zero bytes solely for sizing, never a real
  signature or transaction. The typed length adapter's hash-finalization
  callback is a no-op because it cannot affect these evaluated lengths.
  No full wallet/node execution, signing, account, or UTXO authority.

Rust 1.85.1 exact18/18; independent Python18/18; Blood 0.0.22 grouped
VM2/2 and Clang/LLD19 native release2/2, check and lint (0 findings).
Fresh exact seven-file stage with only two packages. It reuses the
SHA-pinned prior zero-output storage overlay, unchanged from that
verified implementation. All source-only and synthetic, no wallet
private keys, signing, funds, current network requests, fee quotes,
broadcast or current admission.

## Reproduction

From repo root fetch the pinned public reference inputs:
`python3 blood-port/cli-replay/fetch_public_corpus.py`. With Blood
0.0.22 and local Clang/LLVM19 run
`bash blood-port/wallet-versioned-mass-estimate/test.sh`.
Optional `RERUN_RUST=1` and local RUSTC 1.85.1 recompiles the pinned
reference in isolated scratch. Earlier sources unchanged.

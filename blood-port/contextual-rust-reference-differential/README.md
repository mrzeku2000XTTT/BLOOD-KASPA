# Actual Rust contextual-reference differential

This is an **offline test harness**, not a node implementation or production
Rust dependency. The target implementation remains Blood. It compares the
prior verified Blood contextual-window and pruning calculations against
compiled, checksum-pinned original methods in Rusty Kaspa 2.3.0
(`2607c4629fe3eddad4e957247c6955358fc96e04`), rather than only a second
language's reimplementation of the rules.

## What is actually compiled

`stage_reference.py` verifies 16 upstream source files (including the pinned
configuration files), and uses the exact previous source extractor. It
stages original method bodies: sampled window cache hit/miss/reconstruction,
sample selection and bounded heap, DAA increment and non-DAA handling,
difficulty min-size fallback and retarget, exact Kaspa compact target codec,
Uint192/256/320 macro arithmetic, work and measured proof level, pruning
sample/expected point/advance/depth/history checks, and virtual finality.
The complete upstream PMT and block-depth files are byte-identical in the
Rust stage. Uint macro parameter substitution instantiates the original
algorithms at widths 192, 256 and 320 (including original carrying
arithmetic, division, shifts and overflow semantics), rather than supplying
a separate wide-integer implementation.

`reference.rs` has explicit standard-library test adapters for public hash
identities, ordered heaps, complete known header/GHOSTDAG/depth/sampling
stores, selected-chain traversal, lazy cache initialization and the two
iterator operations the selected methods use. Those adapters do not
implement RocksDB, reachability interval allocation, synchronization,
or network authority; the input GHOSTDAG colors and original headers are
the prior separately checked context, not the output of another full Rust
GHOSTDAG run here. The original bodies (not the adapters) compute every
reported window/target/DAA/depth/pruning result. Synthetic sample
memberships are intentionally supplied, not claimed to be actual network
history. This is compilation of selected original Rust methods with
adapters, **not** compilation of full Rusty Kaspa.

Pinned upstream source:
- [Sampled window manager](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs)
- [Difficulty and work](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/difficulty.rs)
- [PMT](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/past_median_time.rs)
- [Pruning](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/pruning.rs)
- [Block-depth](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/block_depth.rs)
- [Wide integer macros](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/math/src/uint.rs)
- [Configuration](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/params.rs)

## Results from actual executable

- All **5,000 non-genesis** rows of the original Custom450 1-BPS
  skip-PoW archive: exact sample memberships and work/hash ordering
  (290,061 DAA/PMT sample references), bits, DAA score, PMT and non-DAA
  sets (first 320 exact prior receipt; after that independent original-score
  threshold, also checked by the original alternate Rust DAA accounting
  method); 4,663 rows change target bits relative to their selected parent.
  Seven separately reconstructed cold-cache rows, not just cache
  inheritance. The input contains actual original metadata and verified
  GHOSTDAG colors, not the expected windows or output values.
- All **22** original pruning advances: actual original methods reconstruct
  the exact advance and validate both depth and historical chain. An
  intentionally reordered history is refused. Pruning point declarations
  match all original archive ordinary headers; this is not adoption.
- Full **3,056-row** canonical contextual-depth digest equals the previous
  independent and actual native Blood result:
  `23d44f73bd6bd4da1359c7ff017852ef5c44e2bc24712096d9a08b17dec1b8de`.
  Scope includes 2,923 non-genesis/non-ORIGIN merge roots and 2,852
  finality points. Five modeled virtual/double-finality pairs match.
  The processing point is the modeled previous selected-parent header
  declaration, not observed historical node status.
- **251 actual captured TN10** fixed-target headers: compare original
  compact target, Uint192 work, and fixed previously independently
  measured PoW digests' threshold and level. All 251 pass the declared
  target, levels exactly equal the prior verified proof receipt. Nine
  distinct compact targets. No new PoW hash computation, nonce search,
  mining or network activity. The prior partial capture still lacks
  complete predecessor, sampled windows, and pruning authority, so **no
  current retarget/PMT or ordinary header admission is claimed**.
- Eight explicit synthetic 10-BPS numerical window controls: 0, 3, 149,
  150 and 661 sample sizes; duration clamp, max target clamp, equal
  timestamp/work/hash tie ordering, odd/even centered PMT, selected-parent
  fallback. Two additional original Rust incomplete-ORIGIN window controls
  refuse insufficient history rather than numeric fallback.
- Fresh direct Blood check/lint: 0 findings. **22 VM** and **24 native**
  tests pass. The tests use the existing unchanged Blood window, compact
  target and work packages. Nine actual fixed target groups check all
  251 measured PoW digests, seven actual archive Rust-reconstructed
  window rosters, and six/eight synthetic cases; the two full 661-sample
  tests run native. The full 5,000-row comparison uses the prior native
  Blood receipts, not another costly full state/body replay.
- Original Rust execution repeated with byte-identical six binary outputs.

No funds, transaction signing, private data, public peers, live state,
proof adoption, mining, or live consensus authority. Neither runtime's
fixture harness is a performance comparison.

## Reproduce

Use a checkout with the original pinned public Rust source and archive
(the original gzip enters with the exact source hash in `run_reference.py`).
The existing full 5,000-row prior receipt is read in its exact compressed,
checksum-bound representation where needed. This package carries an
exact deterministic compressed copy of the original 320-row receipt, so
a clean checkout does not have to regenerate large prior artifacts. Both
raw receipts, if present, must also agree byte for byte. No earlier
package is written by the harness.

```sh
cd blood-port/contextual-rust-reference-differential
python3 run_reference.py --stage /absolute/path/to/context-stage --rustc /absolute/path/to/rustc
python3 generate_blood.py --rust-stage /absolute/path/to/context-stage --check
BLOOD=/absolute/path/to/blood python3 run_blood.py --engine vm --rust-stage /absolute/path/to/context-stage
BLOOD=/absolute/path/to/blood python3 run_blood.py --engine native --rust-stage /absolute/path/to/context-stage
```

The tested compiler is rustc 1.85.1, LLVM 19.1.7 from the previously
verified Debian packages (see `../ghostdag-rust-reference-differential/TOOLCHAIN-RECEIPT.json`);
`RUSTC_BOOTSTRAP=1` is used only for the pinned source's modern let-chain
and unsigned multiple-of syntax. Blood 0.0.22 and Clang/LLD 19.1.7 were
used for the native direct tests. Configure compiler library paths and
Blood's existing toolchain environment as appropriate. The test scripts
use no Cargo or network downloads. Generated Rust source, the compiled
binary and multi-megabyte raw inputs/outputs are reproducible in the
external stage, not shipped. Source and compact numerical vectors
remain small. `VERIFICATION.json` records exact original and staged source
pins and output digests; logs record actual run counts.

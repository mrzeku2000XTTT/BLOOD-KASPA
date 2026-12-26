# Original Rust trusted anticone and sampled DAA cover differential

Independent offline execution of selected original Rusty Kaspa 2.3.0
methods (commit 2607c4629fe3eddad4e957247c6955358fc96e04). This is an
original-code reference test of the trusted-data construction rules, not
a full Rust node or a source of current non-genesis proof authority.

## Original methods exercised

- Original GHOSTDAG protocol, checked parent/mergeset traversal,
  original sparse anticone updates and work arithmetic, from the pinned
  prior original-code differential.
- Original sampled window reconstruction/cache and exact 192/256/320-bit
  arithmetic, sampled DAA score/target and PMT.
- Original DagTraversalManager anticone/antipast traversal and
  GhostdagManager work/hash ordering, original consecutive_cover_for_window
  including the Crescendo selected-parent addition, original
  get_ghostdag_chain_k_depth, and the complete original
  calculate_pruning_point_anticone_and_trusted_data method. Original
  TrustedHeader/ExternalGhostdagData conversion is used to serialize every
  retained pre-prune sparse map. Also original selected-chain backward
  iterator and seq_commit_within_threshold.
- The selected original bodies are unchanged (test-stage method
  visibility widened only where needed); the in-memory store/reachability,
  cache, iterator/dependency, and message serialization adapters are
  explicit. Complete known inclusive DAG ancestry is a bounded bitset;
  no physical pruning/interval layout, RocksDB, mutex concurrency,
  actual virtual-state database, or node admission is exercised.

Pinned source:
- [Original trusted metadata construction](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/pruning_proof/mod.rs)
- [Original sampled-window and consecutive cover](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs)
- [Original anticone traversal](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/traversal_manager.rs)
- [Original trusted data types](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/trusted.rs)
- [Sequence context threshold](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/model/services/seq_commit_accessor.rs)

## Actual original archive results

The original known Custom450 1-BPS skip-PoW archive configuration (K20,
F200, pruning450, DAA 32/min16/rate2, PMT27/rate10) is used. All 1,053
actual input headers have exact pinned original canonical preimages and
identity. No expected cover, GHOSTDAG result, samples or metadata are
input to Rust. Native original methods independently compute the complete
1,052 ordinary selected-parent/color/score/work contexts and sampled DAA
score, target bits, PMT and ordered DAA/PMT rosters, all matching prior
verified Blood receipts. Cases execute immediately at their original
relay in the progressively populated complete-header store, a modeled
single virtual parent (not observed original node virtual state).

| Original point / relay | Point + anticone | DAA cover | Legacy | Retained | Header-only tail | Cutoff |
|---|---:|---:|---:|---:|---:|---:|
|206 / 657|7|68|28|77|43|0|
|602 / 1052|1|65|21|67|44|401|

**Point206:** exact owner order 206,204,205,207,208,210,209; metadata
digest d560f099a51d2ce2b328f8eb004ad649244d09c978db3ea6f5ef924fe39bd3c3,
cover digest 19fd25b3dd5c848defc00f9e409f1a547da62ca22ea0ad0d47e6d50860fff75a.
The original reconstructed trusted metadata still lacks 91 PMT sample
occurrences (13 unique, 11 outside header-only tail).

**Point602:** metadata digest
4ba98fe8bd83519d09381e6128876e73014f851a00de259b7128c9a3ce2e30dd,
cover digest abf7aecf8d48b41bb66a3f8290464c682a2007700f2f85dafc6c2381690a8801.
20 missing PMT occurrences/unique identities, 16 outside the tail.
Exact order, membership, minimum work, per-owner sample/cover rosters,
canonical preimages and all sparse anticone counts match the prior
independently generated and native Blood receipt. Legacy GHOSTDAG data
are also byte-identical to corresponding trusted metadata.

Both original bounded anticone traversals refuse a zero traversal budget.
Fresh Blood **3/3 native** (two actual source-specific Rust comparisons
and wrong source control), **1/1 VM**, check/lint0, one external forged
TrustedCover constructor denied. Both original Rust binary outputs repeat
byte exact. The exact new Blood fixture compares both Rust-derived cover
and metadata digests and every roster/sample list using the unchanged
prior production cover package.

The original Rust point206 cover and metadata digest additionally match
the **previous actually observed isolated native archival trusted-data
transport** receipt: the three observed field66 outer messages are read
from the pinned captured source, exact normalized inner bytes checked
against the prior reconstructed chunk hashes and wire pin
4b0f8ddbde6d81e1448166bd2fb605634086a0ca151945341872c6d7f4c0778b.
This was isolated transport of reconstructed original archive evidence,
not an original historical or current peer; point602's prior proof/UTXO/
SMT flow is not claimed as an observed trusted-data stream.

The original trusted DAA cover is not automatically a complete PMT or
full historical status/cache proof. These omissions are specific to
the explicit historical 1-BPS profile. **Current authentic non-genesis
pruning proof, trusted historical metadata, sampled windows, accepted
state and status are absent**; no current proof adoption/import,
network operation, mining, signing, funds or live state writes.

## Reproduce

Use the original pinned upstream source and existing source-only
checkpoint chunks, restored only into the new private stage. This
harness does not write prior packages. The prior observed isolated
archive receipt is also required for the point206 transport pin crosscheck.

    python3 run_reference.py --stage /absolute/path/to/cover-stage --rustc /absolute/path/to/rustc
    python3 generate_blood.py --rust-stage /absolute/path/to/cover-stage --check
    BLOOD=/absolute/path/to/blood python3 run_blood.py --engine vm --rust-stage /absolute/path/to/cover-stage
    BLOOD=/absolute/path/to/blood python3 run_blood.py --engine native --rust-stage /absolute/path/to/cover-stage
    BLOOD=/absolute/path/to/blood python3 run_blood.py --engine privacy --rust-stage /absolute/path/to/cover-stage

Rustc1.85.1/LLVM19.1.7 verified prior toolchain, RUSTC_BOOTSTRAP=1 only
for the actual original let-chain and unsigned multiple-of syntax;
Blood0.0.22 Clang/LLD19.1.7. No Cargo or download. Verify all source pins
in VERIFICATION.json and BLOOD-SOURCE-PINS.json.

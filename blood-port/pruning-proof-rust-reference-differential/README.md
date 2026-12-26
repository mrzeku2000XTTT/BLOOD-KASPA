# Compiled original Rust compact pruning-proof differential

This offline archive-only diagnostic executes actual original Rusty Kaspa
2.3.0 pruning proof builder, descriptor reconstruction, original incoming
proof-level validation and MLS comparison methods (commit
2607c4629fe3eddad4e957247c6955358fc96e04). The production direction
remains Blood; Rust is an independent development/reference executable.

## Exact compact result matters

On the original retained Custom450 skip-PoW archive, compact proof
point 402 (relay 855) versus point 602 (relay 1052) is **not** a superior
challenger in the original MLS rule:

| | Defender compact 402 | Challenger compact 602 |
|---|---:|---:|
| first qualifying common level | 1 | 1 |
| common block | 370 | 370 |
| level-local work difference | 419,080 | 8,417,186 |
| pruning-period work | 147,776,578 | 120,612,548 |
| total | **148,195,658** | **129,029,734** |

The actual original comparator returns InsufficientBlueWork. Reverse
comparison returns superior at common block 393, with defender total
128,610,654 versus challenger total 147,776,578. Equal 402 or 602 refuses
on equality.

**This is not the same proof geometry as the separately verified full
genesis-rooted projection** (level0, common402, challenger total
195,287,512 versus defender147,776,578). A favorable complete retained
projection is not evidence that the smaller compact proof is superior.
The original archival comparison is not permission to adopt either proof
into an active or current node.

## Original methods and actual input

stage_reference.py pins the exact upstream source and both earlier
verified source extractors. It compiles the original
build_pruning_point_proof, calc_new_proof, calc_level_proof_context,
count_future_size, populate_level_proof_ghostdag_data,
reachable_parents_at_level, proof_from_descriptor, the exact
FutureIntersectRelations, actual TopK, original level-specific GHOSTDAG
protocol and mergeset methods, original work/Uint192/256/320 arithmetic,
original depth-M walk, ProofContext::from_proof, ProofLevelContext methods,
and compare_proofs_inner. Original bodies are unchanged; selected
declarations omit non-required serde/thiserror machinery, two previous
extractors provide exact original arithmetic/ghostdag methods, and the
test wrapper exposes otherwise private diagnostic context locally.

Standard-library adapters provide temporary in-memory stores, bounded
complete known inclusive DAG/selected-chain ancestor bitsets, semantic
read/filter/append behavior and test constructors. The database
allocator, physical RocksDB storage, physical pruning and reachability
interval placement/hints, crash atomicity, and concurrency are **not**
exercised. Original hash-set dominant-child ties use normal Rust hash
maps; repeat execution gives byte-identical proof results for this actual
known retained source. No full Cargo node build.

The fixture independently reserializes the actual original 3,056 source
headers and checks each exact canonical preimage/hash against the
previously pinned original archive-source bytes. It supplies only
previously independently measured historical block levels (no expected
descriptor rows or work outputs are supplied to Rust). The captured
source explicitly uses archival skip-PoW. The test PoW adapter supplies
measured levels, **never claims non-genesis fixed PoW passes**; original
non-skip validation fails closed in a separate control. It is not a new
PoW hash evaluation or live proof verification.

Reference source:
- [Original proof builder](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/pruning_proof/build.rs)
- [Original proof validation and MLS comparator](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/pruning_proof/validate.rs)
- [Depth-M and proof score rules](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/pruning_proof/mod.rs)
- [Original GHOSTDAG](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/ghostdag/protocol.rs)
- [Parent level fallback](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/parents_builder.rs)

## Actual executed differential

Across all **13** actual first-reference pruning advances (through point
2604, relay3055), the original builder, original cached descriptor
reconstruction, and incoming original proof-context reconstruction agree
with the previous independent and native Blood descriptor results on
**3,315 levels and 6,856 exact level-reference occurrences**. Each
original level has one observed candidate attempt (3,315 total). Root,
tip, count, required next-level block, depth-M anchor, score, work,
ordered row roster and complete row coloring digest agree; because the
prior extra dominant tie count/path audit has no direct upstream
diagnostic output, it is not counted as a fresh original observation.
Original incoming validator roots each level through an explicit
synthetic ORIGIN blue; builder root has empty blue list. Root score/work/
selected parent/red list are identical and all other rows' colors are
exact. Direct actual original builder coloring is compared to the
previous Blood color digest, not a fabricated normalized validator
digest.

Actual original MLS decision matrix: 28 compact pairs, 11 superior,
15 insufficient-work, 2 not-enough-headers. First shared qualified level
is 1 for 23, 2 for one, 0 for equality two, no shared level for two.
The original proof validator refuses missing level, empty level, duplicate
header, wrong level, excessive blue or DAA score, and non-skip input with
non-passing test PoW. Four separate genesis controls cover original
singleton descriptor, genesis→first, first→genesis, and genesis→genesis
fallback. Original compare_proofs_inner intentionally considers a
genesis defender superior fallback when there is no common qualifying
level (including genesis versus genesis); it is not a live admission
decision.

Fresh **Blood native 4/4**, VM 3/3 (three prior synthetic mechanics
controls), check/lint0, two external privacy denials. The new native
test rebuilds all 13 actual compact descriptors, revalidates each
complete canonical roster/level coloring, and compares all 28 actual
compact decisions and three genesis decisions directly against the
compiled Rust outputs. All original binary outputs repeated byte-exact.
The two non-genesis no-common cases are actual not-enough-headers
negatives; no positive higher-level/no-common non-genesis case exists in
this selected original progression. The original branch is implemented
but not claimed as an observed positive.

The new ArchivedCompactProof is sealed and derived only from an
original previously sealed ArchiveDescriptor plus same-source
reconstruction. compare_archived_compact_mls preserves original first
qualifying common level, work saturation/equality and no-common fallback
semantics. Every review's adoption flag is false and the explicit
adoption API refuses. No current proof, trusted pruning state, live
ordinary consensus authority or finality status is minted.

Previous companion compiled-original contextual reference separately
tested the pruning chain and modeled virtual/double finality outcomes.
No actual historic node status or physical pruning action is asserted.
No funds, private keys, signing, nonce search, mining, public peers or
network activity.

## Reproduce

Use the pinned upstream original source and prior checkpoint chunks;
the exact raw archival canonical header source is restored into the
**new private stage only** and checks any already-present original raw
copy without writing earlier packages. The test stage is not a node
data directory.

    cd blood-port/pruning-proof-rust-reference-differential
    python3 run_reference.py --stage /absolute/path/to/pruning-stage --rustc /absolute/path/to/rustc
    python3 generate_blood.py --rust-stage /absolute/path/to/pruning-stage --check
    BLOOD=/absolute/path/to/blood bash run_blood.sh vm /absolute/path/to/pruning-stage
    BLOOD=/absolute/path/to/blood bash run_blood.sh native /absolute/path/to/pruning-stage
    BLOOD=/absolute/path/to/blood bash run_blood.sh privacy /absolute/path/to/pruning-stage

Tested rustc 1.85.1/LLVM19.1.7 from previous exact Debian toolchain
receipt, with RUSTC_BOOTSTRAP=1 required for the original let-chain
source; Blood0.0.22 native Clang/LLD19.1.7. No Cargo or downloads. The
generated original method source files, fixture and native executable
are not shipped. See VERIFICATION.json for exact source and output
hashes. No capability to activate current pruning state is provided.

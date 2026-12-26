# Independently compiled original Rust GHOSTDAG and virtual constraints

Pinned Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`, Blood 0.0.22.
This is an **actual independent native Rust execution** of original
algorithm methods, not another Python expected-output implementation.
It is a bounded offline graph differential with test-only store and
work adapters, not the complete Cargo node, RocksDB or production
reachability store, current valid block admission, or live network
sync. No public peers, mining, signing, keys or funds.

## Exact original Rust code compiled

`stage_reference.py` verifies SHA-256 of every original source file
against the pinned supplied reference before extraction. The recorded
staged-source digests are in `rust-reference-receipt.json`.

- Byte-identical `consensus/src/processes/ghostdag/protocol.rs`,
  `mergeset.rs`, `consensus/src/processes/block_depth.rs`,
  `utils/src/refs.rs`.
- `ordering.rs`: only unused serde import / serialization derives
  omitted to compile without third-party crates; comparator and sort
  method bodies unmodified.
- Original `GhostdagData` fields and exact constructor, size,
  add-blue (including sparse anticone map updates), add-red,
  score/work finalize methods, plus exact `GhostdagStoreReader` trait.
  Unneeded RocksDB/serde/itertools methods not included.
- Exact `ReachabilityService` interface.
- Five original method bodies from
  `consensus/src/pipeline/virtual_processor/processor.rs`:
  `virtual_finality_point`, `max_virtual_parent_candidates`,
  `pick_virtual_parents`, `mergeset_increase`,
  `remove_bounded_merge_breaking_parents`,
  and original `MergesetIncreaseResult` enum, wrapped in a
  test-only `VirtualReference` impl with matching fields.
  No method body is modified for different expected results.

`reference.rs` provides **test adapters**, not translated consensus
logic: std-backed maps and complete known parent/ancestor sets, semantic
selected-parent chain walks and forward iterator, a checked 192-bit
work value with numeric high-limb ordering, original 32-byte hash
ordering/identity and exact origin sentinel, and the two explicit
modeled work values. Original Rust `calc_work` itself is **not**
compiled: its two exact results are fixed from floor(2^256/(target+1))
for small official fixture bits0x1d02ca33 = 1,539,502,703 and modeled
large fixture bits0x2100ffff = 1. Level0 only; untested nonzero level
work refuses. Rust's original order-sensitive GHOSTDAG sparse-chain
color algorithm is compiled, while prior Blood uses a complete
bounded context; exact field/wire agreement is therefore meaningful.
Complete semantic test reachability is not a compiled check of
original RocksDB locks or interval inquirer. The test prune lock is a
local mutex; no concurrency claim.

Candidate sampling is controlled with a deterministic **identity RNG
adapter** (range returns its lower bound, shuffle identity), preserving
the exact original virtual method's top-half priority, three-times
candidate cap, mergeset budget traversal/replacements, candidate
antichain handling and red filtering. This compares a controlled
randomization branch, not Rust's actual production random sequence.

Compiler: verified Debian rustc1.85.1 + libstd in isolated scratch,
checksummed against the previous verified signed Debian trixie
Packages.xz/InRelease. No system installation and no Cargo dependency
download. LLVM19 from previously independently verified native
toolchain. Rust1.85's unstable let-chain feature is enabled for the
test compilation via RUSTC_BOOTSTRAP=1 (exact pinned original source
uses this syntax; no alteration to its GHOSTDAG method). Package
identities and hashes are in `TOOLCHAIN-RECEIPT.json`. The raw packages
and compiled binary are not part of published source.

## Actual compiled differential

`run_reference.py` builds the original Rust methods with rustc, executes
on original public fixture graph inputs, serializes Rust field outputs
and compares every original model/filter SHA-256 against the earlier
independently **native/VM verified Blood** `ghostdag-red-virtual-filter`
receipt. Python is only source fixture assembly, input choice and
byte comparison; compiled Rust supplies the actual new outputs.
Both exact native Rust executions (normal and `--check`) match:

- **14 full model pins and 24 virtual-red before/after filter pins**,
  across 1,204 modeled original graph vertices. Six original official
  small GHOSTDAG test graphs, their exact expected 84 non-genesis
  colors/selected parent/score under original mainnet depth and
  explicit diagnostic reduced depth, plus the two original public
  512-row reachability graph prefixes with explicit uniform work,
  K18 and depth128/finality200. Same exact topology, ordering, blue/red
  fields, work, per-row cached-depth/finality and red classification
  receipts as the prior Blood package. No claim these larger fixture
  graph simulation rows have network headers or official expected
  GHOSTDAG outputs outside this compiled comparison.
- **16** additional actual Rust parent-cap / merge-budget model
  outputs: four genuine original parent rosters under four controlled
  cap/budget settings. For example larger non-red original source
  ordinal493, selected491, candidates [489,485,490]; cap3/budget2:
  Rust candidate traversal rejects the first over-budget branch and
  selects [491,490]. Blood matches the exact output and records a
  real nonzero budget rejection. For four candidates with cap1, the
  controlled candidate staging limit is exactly3 and only selected
  remains. Input candidates are known original parent rosters,
  descending work/hash and strictly lower work than selected; modeled
  cap/budget settings are small test parameters, not network policy.
- **42** additional compiled Rust finality results, including 28
  virtual fallbacks (12 raw genesis, 15 raw origin and **one actual
  older non-genesis raw point**). Original dag0 reduced depth model,
  virtual roster [13,14,15,16,18], processing point18: original
  BlockDepthManager walks retained cached history and returns raw17
  (below new processing point), then original virtual finality rule
  falls back18. Larger red graph source row511 with point0 gives
  raw/virtual212; with near point508 gives raw ORIGIN→virtual508;
  incompatible chain point1 gives raw ORIGIN→virtual1.

## Blood controlled cap / complete retained finality adapter

`bounded_virtual.blood` composes the already checked complete bounded
GHOSTDAG, red classification and contextual depth helpers without
modifying earlier modules. Given a sealed diagnostic `RedModel`, it
checks known distinct antichain candidates, strict selected work
maximum, descending work/hash, explicit bounded cap1..255,
budget1..4096 and graph maximum1,024. Controlled identity sampling
caps candidates at3× max parents. It walks the candidate's direct-parent
past minus currently selected parent past with a bounded queue,
enforcing exact merge-set growth budget. On rejection, choose the
same first over-budget ancestor, skip a replacement if another
remaining candidate is in its past, remove candidate descendants and
append replacement. Bounded attempts and decreasing rejected ancestor
index refuse unexpected graphs. It recomputes complete GHOSTDAG,
filters unkosherized bad-red descendant parents exactly once and
recomputes, then returns parent list/blues/reds/work/root/finality as
read-only diagnostic; no sink election or UTXO validation here.
Input relation and state bounds have explicit refusal tests.

The existing contextual cached-depth helper deliberately refuses a
cache below a supplied new processing point where actual pruned
history isn't authenticated. **Only** this complete retained model
adapter adds a narrow diagnostic branch for that below-point cache
case. It checks actual known prior cache is a strict chain ancestor
of processing point and selected, exact source topology is retained,
full forward original threshold walk and independent backward
cross-check, preserves original raw result and then applies original
virtual fallback. Model records whether known retained-below-point
cache was used. No prior pruned/current context source is weakened or
missing ancestor invented, and every report explicitly denies live
authority. The raw17→virtual18 compiled result above tests this
distinction rather than silently clamping raw finality.

`generate_blood.py` pins the actual compiled Rust receipt and emits
Blood expected results from those Rust outputs, not a second Python
oracle. New Blood VM14/14 and native16/16, zero lint. Native includes
both original larger 512-row graphs; VM runs small official test
graphs and controls. All 16 actual Rust cap/budget output pins, 42
actual Rust finality output pins, complete model pins and bounded
negative controls pass. The larger fixture source and finality rules
are modeled diagnostics only. Previous package source untouched.

## Reproduce

Use a pinned original Rusty Kaspa checkout matching the source hashes,
verified local Rust compiler and native system linker:
`python run_reference.py --reference /path/to/pinned/reference --rustc /path/to/rustc --check`.
Use the exact pinned prior Blood packages and isolated TMPDIR:
`python generate_blood.py --check`, `python run_blood.py vm`,
`python run_blood.py native`.
Both compilers operate offline once exact inputs/toolchain are present;
all working files staged in temporary directories.

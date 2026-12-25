# Bounded source-exact SMT branch transition and pruning intent review

**North Star:** an independent native Blood implementation of the same
Kaspa consensus protocol. This is a source-exact stable SMT branch
transition planner on bounded complete leaf evidence, not a storage
engine, current consensus state, or physical prune operation.

Pinned Rusty Kaspa v2.3.0
`2607c4629fe3eddad4e957247c6955358fc96e04`. Compile actual official
`BranchKey::new`, node value codec, sorted leaf update types, complete
`compute_root_update` / `compute_subtree` tree routines,
`SmtBuild::flush`, `BlockLaneChanges::flush_lanes/flush_score_index`,
`SmtStores::prune` and `prune_chunk` with isolated BTreeSMTStore
and mock physical version stores, batches, cache and score range.
Actual official tree/codec/hash-node routines run in the Rust oracle;
independent keyed BLAKE3 and empty-root constants come from the exact
prior verified original fixture generator. No RocksDB dependency or
real storage calls are executed. The independent Python complete-leaf
root also matches the full-build Rust reference root per test.
Existing separate storage code owns physical DB key codecs and journal.

## Implemented in Blood

`tree.blood` performs a bounded source-exact Suffix-Only Leaf (SLO)
recursive branch transition, using 64 explicit complete leaves and
up to 4096 branch changes, with exact MSB-prefix depth, collapsed
64-byte and internal 32-byte values, 0-byte tombstones and actual
KIP21 domain-separated hashes. It preserves the reference's singleton
expansion, merge, record-change and forced child tombstone semantics.
An extra **fail-closed** complete-leaf rebuild checks the resulting
root AND every remaining physical branch position/value before a
transition plan is returned. This is a deliberately stricter bounded
witness guard, not an alternate consensus rule or automatic "repair"
if reference root disagrees.

`plan_flush` rechecks every touch's leaf hash from actual tip and
blue score, maps exact branch version puts, lane version tip puts
and tombstones. It emits the exact logical LeafUpdate, Structural,
max-depth and untouched promoted sibling extra markers in the
official order (base expired keys sorted, promoted extras sorted).
A promoted survivor may need a tombstone at its old child position
even though its own lane was not touched; its key must appear in
Structural markers so pruning can cover it later. Each branch write
is checked for exact marker coverage.

`plan_prune` handles one bounded score-index chunk (64 flush plans,
less than 1024 markers): iterate both LeafUpdate and Structural,
lane delete intents in original marker ordering, deduplicated
branch delete intents sorted by branch depth/prefix, blue score and
block hash; score-range and cache-eviction intents only. It verifies
every actual old branch put is covered and no above-cutoff physical
branch version is included in delete intents. This is a logical
physical-version descriptor, not actual RocksDB serialized keys,
journal writes, deletion or cache eviction. Actual reference prune
invokes lane deletes even for Structural entries where lane version
may be absent; branch key enumeration uses inclusive depth0..max.
No prune permission is exposed.

`surviving` resolves canonical preserved branch versions by exact
identity, score and selected scope; version tombstones shadow older
nodes. It requires every surviving position and value equal the
complete expected tree, otherwise refuses. The archive wrapper also
verifies correct sibling block identity and score691 for every
surviving node despite identical root/branch values.

## Real original archived evidence

Reconstruct four exact logical original archive transitions from
the earlier independently checked original 691 KIP21 mathematical
sequence commitments and original compact parent context:
row489 (blue489), common parent688 (blue687), old692/new691
(both blue691). Use each block's exact original selected parent's
complete two active lanes and actual accepted source lane touches.
The prior private lane-store receipt (full native archived
acceptance, sequence, selected path, original lane store proof)
is re-executed inside the native integration. The sample consists
of these four original version changes, not a complete raw
historical physical DB dump or all versions below a cutoff.
Profile original Go-reference Custom450 Devnet skip-PoW, not current
TN10 authority.

Each exact compiled Rust and Blood original transition generates
six branch puts. For cutoff490, original row489 two logical lane
delete targets and six logical branch delete targets; common688
and sibling691/692 versions are retained. Both distinct canonical
same-blue-score sibling projections preserve all six exact branch
positions and node values from their own block at score691,
producing the same original lane root. No actual prune. The exact logical prune plan is `5eec4ebb12ea36efb9a6c4892eb5a7d6565389c46335052c710be15a61623816`.

* Prior lane-store archive receipt `8409dbbd2034e7c82ffcb7edf1859358fa6db06208e1d0ee74d3b8e876a40a37`
* Exact input pin `5173bb31ef0db35ddb138a1b18d074a1db9a70d7b2a30b2d332a25343c6dee82`
* Actual archive binding `03e8934b170fb88b5509358bba9d6a95b5bcc0a03eb818c4ffc920be963636b4`
* Preserved original sibling lane root `51e1c60c17af49f2788346fae75f9c6a430b79746aebada5fdf41983f2258bbc`

## Important bounded reference discrepancy

A labeled synthetic two-lane edge fixture has keys differing only
in the last bit (depth255 leaf parent). The exact pinned Rust
one-sided incremental update produces a root that does not equal
the independent complete surviving-leaf root (both-touched
depth255 case matches). Blood's exact transition plus independent
complete witness guard **refuses** rather than changing or
self-approving a different consensus result. This is a bounded
mathematical test case in compiled source with in-memory storage,
not an observed public network event, vulnerability claim, exploit,
or active-chain consensus rule change. Preserve actual old,
reference output and complete-root hashes in verification transcript;
deeper official reference validation is required. Exact synthetic prior root `3dad823254224082e5f8739d9a143551232e66e6babd2d98b5e1a922116dc25c`, pinned Rust incremental root `6644c7e8af3accbf3d4544e09d7f65dcb274844f20e6e969ecc61d7d53d7771b`, and independent full surviving-leaf root `3a07dc4ad19f47ecccbe096a5886bc2db5f3f243dbeda072bb8a9227b4ecfcea` are recorded.

Synthetic controls also include empty/no-op, insertion, removal,
split, promotion, unchanged sibling, absent-leaf removal,
forced tombstone and score-index extra marker coverage. No synthetic
fixture grants current authority.

## Current exact refusal

The actual opaque current lane-store refusal is reconstituted from
four genuine TN10 candidates and exact original source/generation.
No authenticated physical branch-version context, flush or prune
authority is available. The previous physical capture is not
re-observed after cloud reset; unchanged original public data and
exact prior receipts reconstruct canonical diagnostic evidence.
No current state, DB, network, peer, keys, mining, funds, signing,
or remote changes. Current refusal receipt `dac45220583939c0bf6027fc450e9b5d941ceca328574f704a15c9f1afb2a45f`. No actual node sync claim.

## Reproduce

Final measured: 13/13 VM tests, 2/2 native algebra tests, 1/1 full archive native and 1/1 current native; all compiler and lint checks zero findings.

Use Blood 0.0.22, Rust 1.95.0, Clang/LLD, protoc and exact earlier
adjacent modules plus hydrated original public data.

```sh
BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 \
python3 -B blood-port/next-tn10-smt-branch-transition-review/verify.py \
 --repo /path/to/BLOOD-KASPA/blood-port \
 --reference /path/to/pinned-rusty-kaspa \
 --hydrated /path/to/hydrated/blood-port \
 --rustc /path/to/rustc --part all
```

Actual original entire fixture, VM/native algebra, physical branch
sample and current refusal each use disposable source-only stages.
The first VM aggregate test exceeded the 64 MiB VM allocation cap;
actual refusal is retained with absolute workspace paths generalized.
Final VM individual control tests have independent reference prune
output, aggregate native covers the two deep leaf-parent variants.
Rust/Python are verification only, not Blood runtime dependencies.

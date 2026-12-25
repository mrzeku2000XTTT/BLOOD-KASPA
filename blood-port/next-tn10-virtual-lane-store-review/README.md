# KIP21 bounded virtual lane-store/cursor authority review

Same stable Kaspa protocol in independent Blood. This read-only module
joins the previous private original archived sequence and notification
receipt to a reconstructed canonical lane version/score-index lookup
and pruning-boundary **diagnostic**. It does not create current
consensus authority, persist a virtual or chain block, or write or
prune any database.

Pinned official Rusty Kaspa v2.3.0 at
`2607c4629fe3eddad4e957247c6955358fc96e04`. Compile and execute the
actual Rust `get_at_canonical`, `start_seek_key`,
`advance_canonical_lane`, `next_lane_seek_key`,
`is_smt_canonical`, `expire_stale_lanes`, `SeqCommitBounds`
read/expiry/cutoff methods, and `BlockLaneChanges` create,
expire/update, and `flush_score_index`. Only the data access/
RocksDB cursor/score scan/batch adapters are in-memory; no compiled
RocksDB cache, real branch DB, actual physical pruning or IBD stream.
The cursor adapter uses the original lane key layout, reverse
big-endian blue score, raw block hash tie-break and bytewise seek.
The prior independent key codec owns physical storage parity.

## Bounded lookup and marker semantics

`open` accepts at most 1024 version rows/markers, 4096 marker keys,
exact logical leaf-update/version correspondence, strict key/score/
block uniqueness and marker-kind separation. The store pin commits
canonical sorted versions and exact per-marker keys. These are
read-only typed logical rows, not raw DB physical records.

`view` uses explicit fork/canonical/pruned membership; a missing
identity refuses rather than converting unknown ancestry to a known
pruning result. ZERO_HASH is treated canonical only in a deliberately
labeled diagnostic imported-marker view, never in this archival
positive or a live authority route. `latest` returns the newest
canonical lane version in inclusive bounds, skipping noncanonical
branches. `page` uses the exclusive raw key cursor and bounded
page length 1–64; min>target yields empty, and the all-FF cursor has no
successor. Caller-provided diagnostic views do not mint current proof.

`expiry` reproduces old canonical LeafUpdate scan in
`[parent-F,current-F)`, unique lane keys in score-index iteration
order, and rechecks each key for a newer canonical version in
`[current-F,parent]`. Structural-only markers never trigger lane
expiry; anticone newer versions cannot keep an expired lane active.
`changes` mirrors the actual sorted BlockLaneChanges map:
expiry followed by re-touch overwrites the structural entry, new and
expired counts cancel for reactivation, and only final changed live
lanes generate LeafUpdate markers. Structural extras may be included
only if disjoint. `prune_cutoff` uses actual saturating inclusive
`blue-F-1`, retaining the lower active boundary. This is a score
bound, not authorization to delete anything.

## True archival proof scope

Reconstruct exact 410 lane version rows and 205 logical LeafUpdate
marker rows from the original public Custom450 Go-reference Devnet
archive's blue score band 487–691, using the previous exact independent
KIP21 fixture generator (691 original mathematical sequence
commitments, original canonical headers/bodies, both original sibling
sequence contexts). This is a reconstruction from original archive,
**not a dump of original lane database rows**, and not full native
consensus/UTXO replay of all preceding rows. Profile skip-PoW,
two active lanes, finality/inactivity 200. The archive contains no
proven physical structural-extra branch-index metadata; this
scope has zero lane expiries, no extra structural marker claim.
Synthetic labeled tests exercise structural markers and expire/re-touch.

12 compiled Rust actual original archive cursor/expiry cases for
three selected-path views, full/two partial pages and expiry.
Independently pin the source, parent path from genesis (233 rows),
and both prior exact journal selected paths (234 rows). Old692 and
new691 are distinct same-blue-score block versions, not fungible
rows. Both respective views return their own exact block identity
as the latest lane version at score691 despite same tip values.
Parent688 latest version score687. Recompute actual pure Blood
active-lane roots from exact original selected lane read results
and verify match previous native rooted sequence receipt. Expiry
band [487,490] finds no lane stale because both latest parent lane
versions at 687 remain in [491,687]. Both updated lanes retain
active count2, two logical leaf keys and no lane expiry markers.
Pruning cutoff490 preserves inclusive minimum491. Physical branch
storage/pruning and ephemeral virtual own SMT are unproven.

* Previous sequence receipt `c58d779cc5a2aef0cb7ba08d21542beb7fa56191074b2401335fde55b305f9a4`
* Lane-store pin `c2a0bb7157de36093d67e67dc9baddcdb75452df10cd0a12eb46bf4bdc55b756`
* Parent chain pin `42ecef36c48957a32df991b23359a41ca37eabb6e411ac652490c059e0f55178`
* Parent lanes root `3dbbb99b2ccce8d201b3bc1077e9c7289afec23db21581b406eab9fc909b3757`
* Both sibling lanes root `51e1c60c17af49f2788346fae75f9c6a430b79746aebada5fdf41983f2258bbc`
* Archive review `8409dbbd2034e7c82ffcb7edf1859358fa6db06208e1d0ee74d3b8e876a40a37`

Opaque `review_archive` requires actual private previous sequence
receipt and exact known archive source roster/pins, never accepts
caller detached "is canonical" booleans for authority. Its
`current_authority` always refuses.

## Current actual refusal

The current wrapper reuses the exact previous private current
sequence/notification refusal. All four genuine current candidate
identities remain blocked: no authenticated lane store, cursor,
pruning or current authority. Receipt `2a9edaff17c679673421aeacbbf0ed83f29195fdfd038995d3c74cb049350f5a`. The original capture physical state
has not been re-observed after cloud reset; the previous recovered
receipt and unchanged original public canonical source regenerate
the same current diagnostic evidence. No network dial, public
state, mining, signer, funds, secrets, or storage changes.

## Verification

Measured: VM2/2 and native2/2 store, native1/1 original archive and native1/1 current refusal, zero compiler/lint findings.

37 labeled synthetic reference cases cover cursor clipping, inclusive
bounds, max key, fork/pruned/zero-imported adapter semantics, expiry,
score-marker separation, reactivation and structural extras.
Blood-only negatives refuse missing relation/version/marker. Actual
native archive integration re-executes the previous accepted-diff,
selected-path, and compact sequence proof before applying the
bounded lane-store check. The final engine receipts are in the
three verification logs. Rust and Python are test oracles only,
not Blood runtime dependencies.

```sh
BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 \
python3 -B blood-port/next-tn10-virtual-lane-store-review/verify.py \
 --repo /path/to/BLOOD-KASPA/blood-port \
 --reference /path/to/pinned-rusty-kaspa \
 --hydrated /path/to/hydrated/blood-port \
 --rustc /path/to/rustc --part all
```

Blood 0.0.22, Rust 1.95.0, Clang/LLD, protoc. Use the exact verified
adjacent earlier source modules and hydrated original public records.
Separate store/archive/current stages are reproduced independently;
temporary isolated source stages never edit previous modules.

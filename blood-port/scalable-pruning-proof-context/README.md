# Scalable non-genesis pruning-proof geometry and apply context

Blood 0.0.22; pinned Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`. Replaces the earlier proof
geometry's standalone 16-canonical-header/128-level-row laboratory
limits for this separate verified package, using exact previous generic
5,001-vertex GHOSTDAG engine source with bit-packed ancestry and
last-direct-parent-use retained coloring context. New bounds: 4,096
unique canonical source headers, 65,536 actual header parent or
proof-row references (separate limits), 16 MiB source bytes, 16 KiB
per canonical preimage, levels within exact pinned profile.

**No ordinary current proof adoption, full authenticated historical
DAA/PMT, trusted set, UTXO/SMT state import, network or mining.**
Actual non-genesis numerical comparison and apply geometry are
verified against the original publicly archived custom Devnet
skip-PoW data, not a newly mined or actual captured current TN10
pruning proof.

## Exact references and reusable source

Pinned [proof validation and MLS comparison](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/pruning_proof/validate.rs),
[proof apply/reachability](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/pruning_proof/apply.rs),
[depth anchor / pruning source](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/pruning_proof/mod.rs),
[GHOSTDAG exact checked parent and work rules](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/ghostdag/protocol.rs),
[parents at level](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/parents_builder.rs),
[fixed proof of work level](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/pow/src/lib.rs)
and exact [configuration](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/params.rs).
The previous exact staged generic scalable GHOSTDAG
`archive-continuous-pruning-full/engine.py` produced the unchanged
`coloring.blood` SHA256
935754914b47713b25c3bcc37b37d3bb7cab563e50a2e59db4b161d8bc2304b8.
The generator independently confirms exact source equality rather than
creating a second approximate coloring algorithm.

Actual [original custom pruning Devnet archive](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04/testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth)
is explicitly max level254, M16, K20, direct parent cap81, F200,
skip-proof-of-work=true. Its exact 5,001 original headers and state
replay were already independently verified in archive-continuous-pruning-full
module; this separate proof work uses actual initial 3,056 headers
including original canonical IDs and actual previously independently
measured fixed header levels, not synthetic blue scores or invented data.
Canonical bytes and levels are bound to the immutable exact
source-specific receipt; original actual post-genesis PoW did not meet
declared target in this skip-PoW archive. **No conversion of this scope
to TN10 is permitted.** Native recomputes each included canonical
BlockHash and per-block target work; it does not repeat the previous
full archive PoW evaluations or transaction-state replay.

## Bounded sealed API

- `kaspa.scalable_proof.open_archive(data,expected)` accepts only
  the independent exact source bytes of original first3,056 rows,
  hard-pinned SHA256
  27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2.
  Source frame KBSPS001, count u64 LE, each raw 32-byte ID,
  measured-level u8, length u32 LE and canonical preimage.
  All canonical identities parsed/checked, compact target work
  recomputed, score caps/parent origin/duplicates validated, parent
  IDs mapped by sorted hash index and binary search. Complete original
  topology requires all declared parents retained earlier.
- `open_current([Raw{id,preimage}], expected)` pins exact source order
  via KBSCUR01 count + ID/length/raw header (u64 lengths), and genuinely
  measures declared-target PoW and derived block level for each
  non-genesis source row, independent of the supplied expected digest.
  The canonical configured TN10 genesis identity alone has special
  max-level handling. No unknown earlier parent row inserted as
  authenticated; proof root can have unknown pre-proof parents,
  other rows must retain a genuine earlier applicable parent. Exact
  current pinned M1000, K124, max level250, direct parent cap16.
  Content identity/PoW check is not authenticated historical status.
- `archive_geometry(source,point)` derives the full ancestor-closure
  proof projection from actual original direct-past graph; for each
  level include precisely those real measured-level headers in the
  full ancestor set. This valid full known ancestor proof candidate
  is **not** a claim to the source's specific minimal descriptor
  builder's exact output, nor an actual transported proof.
  `current_geometry(source,point,rosters)` checks supplied current
  proof rows without an archive shortcut. For each level separately:
  exact required membership count and uniqueness, actual block level,
  retained parents-at-level (with configured genesis fallback when
  source header lacks that high level), increasing canonical global
  work edges, antichain, exact level-local GHOSTDAG from compact
  target work max with source's level work floor, derived score and
  tip by local work/hash. Require actual selected tip anchored to
  pruning point (or its applicable higher parent), last position,
  minimum 2M score for non-genesis-root proof and upper-level M depth
  anchor present in next lower level. Full archive extraction may
  move its computed maximal terminal local tip to last while
  preserving topology; current supplied proof must already have
  valid ordering. Aggregate memory is bounded per level, not a
  quadratic matrix of all proof occurrences. Opaque Geometry
  returned only after all checks; summary explicitly denies
  historical DAA authority or adoption.
- `compare_archive(s,defender,challenger,defender_relay,challenger_relay)`
  requires same exact independently pinned original source and sealed
  geometries, actual canonical archival relay declares its matching
  pruning reference and selected-chain ancestry is derived from
  actual original global work/hash, not caller-supplied arbitrary
  numbers. Exact source first qualifying common-level rule (ascending
  level, challenger selected-parent chain until shared header anywhere
  in defender level): compare saturated U192 local work differences
  plus actual archived relay-minus-point work; equality favors
  defender. This scope is full known non-genesis rooted archive
  proof; if no qualifying common level, return MissingHistory
  rather than purport to decide an unavailable proof/relay history.
  Prior pinned comparator implements source fallback branches in its
  earlier small proven scope. This scalable archive comparison is
  explicitly conditional; no current comparator can authorize a
  peer's claimed relay work or actual imported state.
- `archive_apply_geometry(s,g)` uses sealed exact complete archive
  proof projection to independently recompute scaled all-level
  retained reachability: work/hash sorted canonical parent union,
  maximal antichain reduction, actual complete original direct
  parent set match at every row, derived selected parent agrees with
  exact level0 reconstructed GHOSTDAG. Derive actual source PP
  selected-parent threshold walk (F200), first-direct-parent
  qualification, exact override map, include threshold crossing,
  independent inactivity shortcut header sequence root. Check exact
  override in maximal parent set. Opaque ArchiveApply contains
  complete structural retained apply geometry only; trusted set and
  snapshot state authority explicitly false.
- `current_adoption(g)` rejects even fixed-target current proof
  geometry with MissingHistory, and rejects archival scope distinctly.
  No ordinary-state issuer or database mutation. Actual complete
  current production-sized trusted history, relay, MLS proof adoption,
  window context and matching state remain separate gates.

## Verified actual original non-genesis proof projections

Separate Python oracle reads original archive canonical header
source and prior independently measured per-header levels;
independently constructs exact full ancestor proof candidates using
Python integer sets/dictionaries, reconstructs per-level local
GHOSTDAG, checks anchors, derives actual relay work and comparison,
and independently computes all-level application layout. Native
Blood uses scalable packed bits and separate actual arithmetic.
Every resulting per-level row's selected parent, blues, reds,
derived work, score and order are committed into identical
KBSPL001 digests.

| Actual original pruning point row | Actual first referencing relay | Level0 rows / score | Total rows across 255 levels |
|---:|---:|---:|---:|
| 2200 | 2653 | 2201 / 2200 | 3004 |
| 2604 | 3055 | 2605 / 2604 | 3518 |

Native matched complete independent digests:
- point2200 `175515d5bb7cfcd6a25fdaf04947b52edbe01c0b3ff4e6d3ad3d40a47d4cc164`
- point2604 `720ffaf6a2446a225ef1bcafb957316e45dae3025902a23748d9d8b02a79bd22`

Actual first qualifying common level0, common row2200. Exact
conditional defender work total 630,074,071 versus challenger
872,935,932; latter wins only under the original archived scope.
Reverse comparison and equal proof/relay correctly favor defender.
Wrong actual relay or current-adoption request refuses.

Actual point2604 scalable structural apply retained **2,605 vertices**,
65 selected-chain rows, 64 selected-parent overrides. Selected
context2603, threshold cutoff2398, inactivity shortcut2401,
shortcut canonical sequence root
f0f724707b01fd0bd3ae88c6c06f54d62460a48a24dd99b9131a7009f0dda5bf.
Exact full retained all-level layout digest
4d60710c68c6921deaf4ddb863788ce290ad2ca3659609eedf2e6287979a5f8d.
No actual state/trusted-set application or physical pruning.

Actual current Testnet-10 capture rows6 and7 have true measured
fixed-target non-skip proof. This package rechecks them and
explicitly rejects cropped two-row current proof and padded 251-level
proposal: M1000 current proof requirements remain unchanged. No
genuine current complete non-genesis proof was located among available
local sources; current shared declared pruning hash 640d362f… remains
outside original captured 251 headers. No public peers, reference
client request or new mining. An actual non-genesis reference proof
and trusted history/SMT/UTXO dataset remains a future requirement.

## Tests and bounded checkpoint

Actual Blood VM2/2, native3/3, check and lint0, four external compile
privacy denials (raw Source/Geometry construction, private geometry
issuer, ArchiveApply report mutation). Native scale test recomputes
both original per-level proof contexts and 2,605-row Apply geometry
in one execution, not a synthetic output or prior state receipt
substitution. Full original archive PoW-level measurements and
state replay independently pre-existed; new proof/apply geometry is
fresh verified output.

Raw archive-source.bin is 1,856,474 bytes and excluded from public
source commit. Exact deterministic gzip/Base64 ASCII checkpoint
split into two files each under 512 KiB with strict bounded
materialize.py. No symlinks or overwrite, exact expected byte length
and hard-pinned raw digest; exact absent restore and --verify-only
were tested. Test stage reconstructs exact raw fixture if absent.
Generate --check verifies original pinned source, existing earlier
archive receipts, native coloring source, current public capture
fixed-proof receipt, every new independent result and encoded chunk.
Previous original raw full-archive receipt may itself require
earlier archive-full materialize helper.

~~~sh
python3 materialize.py
python3 generate.py --check
BLOOD=/path/to/blood bash run_tests.sh vm
BLOOD=/path/to/blood bash run_tests.sh native
BLOOD=/path/to/blood bash run_tests.sh privacy
~~~

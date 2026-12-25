# Merge-set ordering — narrow offline Blood v0.7 lab

The output of the v0.6 checked DAG membership helper is deterministic local-row order, **not** consensus order. This package supplies the next primitive: ascending order of already-known candidate members by their supplied Kaspa blue work and raw hash. It also implements an independent post-coloring iterator over already-classified ascending lists.

## Reference and exact contract

Reference source in the user's Rusty Kaspa v2.3.0-based archive:

- consensus/src/processes/ghostdag/ordering.rs — SortableBlock::cmp compares blue work, then hash; GhostdagManager::sort_blocks collects and sorts by this key.
- consensus/src/processes/ghostdag/mergeset.rs and protocol.rs — unordered membership is sorted before ghostdag_from_mergeset's color decisions.
- consensus/src/model/stores/ghostdag.rs — ascending_mergeset_without_selected_parent merges two already-ascending blue/red lists after skipping blue[0] (selected parent). The archived test_mergeset_iterators uses six blocks and returns hash words [4,2,5,3,6]. This fixture is reproduced here.
- consensus/core/src/lib.rs — BlueWorkType is Uint192. crypto/hashes/src/lib.rs — Hash derives Ord over its raw 32-byte array, and Hash::from_u64_word writes LE u64 to the last eight bytes. A hash tie-break is byte lexicographic, not reversed little-endian numeric order.

All metadata rows have a 24-byte little-endian unsigned work field and 32 raw hash bytes. Each row corresponds to a distinct already-known block hash; selected and member IDs are local metadata row indexes.

- ordered_members(keys, members, selected) -> Option<Vec<u64>>: sorts a supplied, previously validated membership set excluding selected. The selected index must exist. Returns successful empty vector for an empty membership set.
- merge_colored(keys, blue, red, selected) -> Option<Vec<u64>>: blue[0] must be selected. Remaining blue entries and all red entries must already be strictly increasing by the same key; returns their ascending merge, **excluding selected**. It does not choose colors or implement K-cluster checks. The selected parent is intentionally not compared to blue[1] because selected is stored separately at the front, regardless of the sorted remainder.
- Both validate the full table's byte lengths and uniqueness of hashes before processing candidate indexes; duplicate hashes with same or conflicting blue work reject. Reject invalid row indexes, missing selected, membership including selected, repeated member IDs, overlapping colored lists, malformed or unsorted colored lists. None denotes invalid input. Rust's valid store/set supplies unique identities and known work; these are defensive lab boundary policies, not new network consensus rules.
- MAX_LAB_KEYS = 1,024 full metadata rows (including selected), checked before any sorting. Member/blue/red counts cannot exceed the supplied bounded table. This is a conservative **laboratory** resource cap, not Kaspa's consensus merge-set bound; caller must bound raw decoding/allocation before invoking and validate real consensus limits. Sorting validates uniqueness via a hash-index sort and then sorts candidate indexes by work/hash; no quadratic duplicate scan. Colored merge is linear after full-table validation. Index buffers are bounded; no host services or network.

## Evidence

Verified Blood 0.0.22 compiler, offline, no verdict cache. Type check passed; 28/28 VM and 28/28 native tests (Clang 19.1.7) passed; zero lint findings. Nine handwritten test groups include the archived Rust iterator fixture, high-limb unsigned work and lex hash ties, duplicate hash cases, malformed input/indices, empty lists and laboratory cap exact/overflow. Generated independent Python standard-library int.from_bytes(..., "little") and raw bytes ordering produces 19 additional groups comprising 282 comparisons:

- All 120 permutations and all 32 blue/red splits of the five-member upstream-derived fixture.
- 128 comparisons across 16 seeded synthetic tables with 0/max values, 64/128/191-bit boundaries, equal work and random 32-byte hashes; varied selected row and subset, independent Python ordering.
- Two checks of a scrambled 320-member table crossing the standard-library sort's small-index-buffer case, including equal work and the hash word's low byte wrapping at 256.

No upstream Rust binary execution, live chain replay, work derivation, ancestry verification, coloring, blue score/work calculation, consensus acceptance, reachability store, mining, or live network/fund activity. No claims of full GHOSTDAG parity or performance. Caller must combine with checked membership and validated work/hash records. This isolated package does not import the v0.6 membership module; row-index interface is intentionally compatible with that module's output.

From this directory with pinned compiler and approved native Clang toolchain:

~~~sh
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
python3 tools/generate_oracle.py --check
DB=$(mktemp -d)
blood --db "$DB" check
blood --db "$DB" test --engine vm
blood --db "$DB" test --engine native
blood --db "$DB" lint
~~~

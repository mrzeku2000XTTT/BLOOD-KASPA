# Checked DAG merge-set membership (offline)

`checked_mergeset(offsets, edges, declared, selected) -> Option<Vec<u64>>` computes **which previously known vertices are in a new block's merge set, excluding its selected parent**. The selected parent must already have been chosen. Only the supplied finite, ancestor-complete parent graph is used; this is neither a node nor a complete GHOSTDAG implementation.

For a valid antichain of distinct declared parents, take the union of their inclusive ancestor sets and subtract the selected parent's inclusive ancestor set. Overlapping branches contribute each vertex once. For example, if 4 follows 2 and 5 follows 3, and 2 and 3 share parent 1, declaring [4,5] with selected 4 returns [3,5], not [1,3,5]. A singleton declared parent returns a successful empty vector.

## Input contract and errors

* A caller maps unique block IDs to topologically increasing row indices 0..n-1. Node i's direct parents are `edges[offsets[i]..offsets[i+1]]`. Every parent index must be smaller than its child. All rows must be supplied, including row zero with no parents. Multiple root rows are not intrinsically rejected. The module cannot verify that the caller omitted no historical edges or vertices.
* Reject malformed offsets, an out-of-range/self/forward edge, a repeated edge in a row, a missing selected parent, duplicate declarations, an unknown index, or an ancestor relation between any pair of declared parents. Rejections are `None`; this offline interface does not expose Rust's rejection witness or storage/reachability error variants. It also validates the representation, including rows unreachable from the request.
* The Blood pass propagates two membership flags down the supplied edges in decreasing row order. A flagged edge into a declared parent witnesses a disallowed relation. The result is enumerated by increasing **local row index for determinism only**, not by blue work/hash. Runtime O(vertices + edges + declared parents), working memory O(vertices), plus output. No sparse or persistent reachability index and no production block limits/denial-of-service budget are supplied.
* No selected-parent selection, blue/red classification, K-cluster checking, blue score/work calculation, consensus ordering, pruning/staging area or store I/O. No hashes, keys, network or funds are used here.

## Evidence and reproduction

Reference: source bundled in the user's v0.5 archive, `consensus/src/processes/ghostdag/mergeset.rs`: ordinary and checked unordered merge-set traversal, Rust tests `checked_mergeset_detects_related_parents` and `checked_mergeset_returns_reachability_errors`. See `consensus/src/processes/ghostdag/protocol.rs` for the later sort and classification, deliberately not performed here. The archive pins Rusty Kaspa v2.3.0; this package compares to the archived source and fixture, **not** an independently compiled Rust oracle, full-chain replay, or independent confirmation about latest upstream.

Verified with Blood 0.0.22 VM: 8 test groups, including the archived Rust fixture's expected set, four antichain rejections, a 64-wide declared edge set, a shared-ancestor diamond, invalid representation cases, and one differential test. Its 672 checks cover all 21 rooted, connected four-vertex DAGs representable with a fixed topological labeling, times all 32 nonempty declared-subset/selected-member choices. A separate Python per-tip stack walk yields expected masks; 16 denotes invalid and 0 denotes a valid empty set. The comparator checks output multiplicity and local order as well as membership. This is no substitute for larger real fixtures or upstream Rust differential tests.

From this directory with the pinned compiler on PATH:

```sh
python3 tools/generate_oracle.py --check
DB=$(mktemp -d)
blood --db "$DB" check
blood --db "$DB" test --engine vm
blood --db "$DB" lint
```

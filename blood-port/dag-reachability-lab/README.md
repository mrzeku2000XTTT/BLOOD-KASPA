# DAG ancestry from assigned reachability intervals

This Blood module answers **“Is A a DAG ancestor of B (including itself)?”** without traversing the entire DAG. It consumes an already-built, coherent reachability snapshot: the selected-parent-tree intervals of A and B and the sorted intervals of A’s future covering set. It is a read-only algorithm component, not a consensus node, a graph index builder, or evidence of synchronization.

**Where it fits.** [BLOOD-KASPA's DAG replay](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/dd615a2/blood-port/dag-state-replay/README.md) maintains bounded, ancestor-complete tables and reuses GHOSTDAG coloring. This proof targets the Rust reachability store's query algorithm instead of reimplementing coloring or publishing another replay table. It isn't wired into that workspace’s store or node. Future integration requires a proven hash-to-interval mapping and coherent future covering sets from the same state generation. Do not substitute untrusted intervals for validated reachability data.

## Algorithm

1. A contains B's entire interval: B is on A's selected-parent subtree, so return true.
2. Otherwise, binary search the future covering intervals by their start against B's **end**, the unique point allocated to B.
3. An exact start match succeeds. On a miss, only the immediately preceding interval can contain B; check its **entire interval**. With no covering ancestor, return false.

For example, on the pinned fixture's diamond with parents 2 and 3 of block 4, a selected tree choosing 2 does not put 4 below 3 in that tree. A covering item restores the true DAG ancestry 3 → 4 and its descendants. Parallel siblings 2 and 3 remain unrelated.

The binary lookup is logarithmic in the covering-set length. This standalone public adapter first scans the spans for range/order validity, so the full call is **O(k)** for k covering items. The adapter returns None for empty or unassigned block spans, forbidden endpoints, reversed bounds, or a cover that is out of order or overlaps. Empty covering *lists* are valid. The lab treats stored block intervals as nonempty; this is not a port of the upstream allocator's empty capacity sentinels. Local shape checks are not proof that an index is complete, correctly attributed, or valid for a specific chain.

## Reproduce offline

Requirements: Python 3.10+, Rust 1.95.0, Blood 0.0.22. No Cargo dependencies or network calls; with compatible Clang/linker installed, use native too. Use the pinned official source tree if the current project is an overlay:

```sh
python3 -B verify.py --source-root /path/to/rusty-kaspa-v2.3.0 --rustc rustc --blood blood --native
```

The runner verifies SHA256 for [interval.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/reachability/interval.rs) and [inquirer.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/reachability/inquirer.rs), extracts the unchanged Rust methods, compiles with debug assertions on and runs them against a minimal interval/cover store double. Hash identity is represented by a local test index; neither the full Kaspa crate nor actual DB is compiled. Code under test includes Interval::contains, is_chain_ancestor_of, is_dag_ancestor_of, binary_search_descendant and the debug ordering assertion.

All 144 ordered pairs in the upstream 12-block manual topology and all 256 in a 16-block braided graph with intervals near u64::MAX are checked (400 pairs total). Reference intervals are assigned by an independent DFS of a fixture selected-parent tree, not by reimplementing production reindexing. A Python graph traversal establishes expected ancestry directly from edges. Compiled Rust must first agree with graph traversal for *every* pair. Blood VM and optionally native tests then compare to the actual Rust answers. Six additional input-validation groups are Blood-only, not Rust parity claims. All graph records are deterministic, synthetic/offline fixtures; no signing, wallet access, mining or peer connections.

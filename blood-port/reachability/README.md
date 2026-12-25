# Bounded DAG reachability reference (Blood)

This is an independent **offline** reachability checker for supplied, topologically ordered DAG snapshots. It implements the observable ancestor/membership semantics of Rusty Kaspa v2.3.0 on bounded public fixtures, not the production interval-based reachability store. It never chooses a selected parent or verifies a Kaspa block.

## APIs

- `snapshot(offsets,edges)` validates compressed sparse row adjacency: row `i` has parents at `edges[offsets[i]..offsets[i+1]]`. Local IDs are dense row indexes; each parent must precede its child. Every row is validated in advance, including duplicate and invalid edges. Multiple disconnected roots are allowed for this reference graph. Invalid shapes, cycles by forward/self-reference, or out-of-bounds references return `.None`.
- `ancestor_mask(graph,queried)` returns one 0/1 byte per row, including self. Descending row traversal ensures every reachable child's mark propagates to its parents exactly when the lower row is ready to propagate.
- `is_dag_ancestor_of(graph,this,queried)`, `is_strict_dag_ancestor_of`, and `is_any_dag_ancestor(graph,candidates,queried)` return `.Some(bool)`; missing IDs return `.None` rather than false. The strict variant excludes self; an empty candidate set returns false for a valid target.
- `selected_chain_mask(graph,selected,queried)`, `is_chain_ancestor_of` and `is_strict_chain_ancestor_of` follow a supplied selected-parent map. Every selected row must be an actual direct parent, or the sentinel equal to the graph's row count for a root. No GHOSTDAG scoring or selected-parent calculation is implied.
- Graph data is copied on construction; queries do not modify caller data or graph.

Limits: 20,000 rows and 100,000 parent edges per snapshot. These are local prototype resource limits, **not upstream consensus rules**. Snapshot validation and each DAG mask are O(V+E) time and O(V) additional storage, apart from the graph copy itself. Chain-mask queries validate all selected edges first, then follow one chain. This intentionally straightforward implementation is a differential oracle, not a performant replacement for upstream `is_dag_ancestor_of` using interval containment and binary search in future-covering sets.

## Upstream evidence and bounded validation

- `consensus/src/processes/reachability/inquirer.rs`, SHA-256 `152cf17a07f0d70a46ac444cae262a7e19fdad8963a2748a32bd27d6dffe667b` defines inclusive DAG/chain ancestry and strict-chain semantics.
- `consensus/src/processes/reachability/tests/mod.rs`, SHA-256 `6f192216e5a8b8ca98d60e57f0227844375f471d1ebbf8ac6140e13e3270c6b1` has an explicit past traversal reference for transitive closure comparison.
- `testing/integration/src/consensus_integration_tests.rs`, SHA-256 `e285030fa4a016de54ad62dbd2b93f3482e4ad3f459319898bc8d0aafd4bcab4` loads the large compressed DAG files into its interval-validation stress test.

`oracle.py` parses the original public fixtures and checks unique IDs, topology and selected-parent membership. It computes expected masks with an explicit Python stack/visited-set traversal independently of the Blood algorithm. It prepends a virtual ORIGIN row to each graph, matching the genesis-parent convention in the upstream stress test; label-to-row mapping preserves all fixture edges. The original input files are unchanged, and SHA-256 plus query indices for every fixture are recorded in fixture-manifest.json.

Coverage:
- Six small original `testing/integration/testdata/dags/dag0.json` through `dag5.json`: exhaustive 1,932 ordered pairs for DAG membership and 1,932 for selected-chain membership. The fixture-supplied ExpectedSelectedParent fields are explicitly validated, not recomputed. Both inclusive and strict pair APIs are independently checked against those same memberships, excluding self in strict mode.
- All six original compressed `testing/integration/testdata/reachability/*-dag-blocks-*.json.gz` graphs at 2^12, 2^13 and 2^14 nominal sizes, including both fixture families: full graph snapshots with 4,092–16,334 rows and 7,448–32,882 edges after ORIGIN insertion. Deterministic root, intermediate, merge, end and seeded rows are sampled; for each sampled row, the expected ancestor-mask checks **every** candidate row. 482,117 large-graph DAG memberships compared.
- Total **484,049 DAG membership bits** and **1,932 selected-chain membership bits** across 12 upstream fixtures per test lane. This does not count each bit as an independent test declaration. Actual suite runs 19 declarations (12 fixture tests, 7 focused negative/semantic tests).
- Additional checks: disconnected roots, self/strict behavior, nonchain DAG ancestors, unknown IDs, invalid selected maps even outside target path, malformed CSR, duplicate/forward/self edges, fixture decode corruption, local resource limits, and input preservation.

The compressed source graph encoding in fixture_tests.blood is solely a compact generated **test** representation (hex of degree bytes and positive little-endian u16 parent distances). It is not Kaspa wire encoding. Large fixtures are sampled by queried row, not exhaustive V×V. The upstream Rust stretch test also performs incremental insertions, interval validation/reindex and seeded extension chains; those operations are **not** ported here.

## Reproduce

With official Blood 0.0.22 and isolated native Clang 19.1.7:

```sh
python3 oracle.py --check
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
blood check
blood test --engine vm --timeout 180
blood test --engine native --dev --timeout 180
blood test --engine native --release --timeout 180
blood lint
```

All three lanes executed and passed 19/19 declarations. Full check and lint passed. Independent oracle regeneration matched. See VERIFICATION.md.

No Rust execution, reachability DB persistence, interval assignment, reindexing, incremental updates, GHOSTDAG classification or state-validation claims. No external connectivity, funds, keys or signing.

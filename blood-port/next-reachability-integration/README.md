# Hash-based DAG ancestry from one verified Blood snapshot

This connects the merged interval query to the existing bounded Blood DAG admission and snapshot restore code. Previously the caller supplied intervals and a future-cover list. Now the caller supplies two block hashes and one index reconstructed from a validated level-0 DAG. There is no Rust or Python on the runtime path.

**API** (in `kaspa.dagstate`):
- `reach_index(state) -> Option<ReachIndex>` builds from an admitted DagState.
- `restore_reach(bytes) -> Option<ReachIndex>` first restores the canonical BGDAG010 snapshot. Existing restore recomputes GHOSTDAG coloring and checks the stored selected-parent, ordering and work witnesses before constructing state.
- `is_ancestor_by_hash(index, ancestor, descendant) -> Option<bool>` returns an inclusive relation, so a known hash is its own ancestor. `.None` means unknown, malformed or unavailable, not “definitely unrelated.” An old index cannot recognize later blocks; rebuild for a new snapshot. It owns its data and does not accept independently provided intervals, parent edges or cover records.

**How it works.** Build subtree sizes in reverse admission order using the selected parent from the checked Blood state. Assign compact selected-tree intervals in admission order among siblings. For each source block, take the roots of maximal selected subtrees in its DAG future outside its own tree interval: a descendant is a cover root exactly when its selected parent is not a DAG descendant of the source. This uses the existing checked ancestor table and the same snapshot's parent edges. The cover roots are disjoint; order by interval end, then call the unchanged merged Blood reachability query. Hashes are resolved against that same bounded index. Missing parents during admission or an incomplete snapshot cannot yield a fabricated negative.

## Verified offline

Blood 0.0.22: **9/9 VM and 9/9 native**, clean check/lint. Rust 1.95.0: source-pinned, compiled v2.3.0 inclusive interval/ancestry/future-cover lookup with a small store double; independent traversal of direct graph edges checks its answers. Seven canonical snapshots were built, reopened and queried by hash:

- **1,810 ordered pairs per engine** across 98 rows: 676 true (including reflexive cases), **253 true outside the source's selected-tree interval**. Every computed interval and the ordered 79 cover entries were compared, not just the final booleans.
- Six pinned upstream DAG test vectors use labeled fixture IDs padded to 32 bytes, not real block hashes. The seventh uses **eight actual archived hash identities** and their parent links from the genesis-rooted custom Devnet fixture. This archive uses skip-PoW and is not TN10 or mainnet data.
- Negative controls cover malformed/unknown endpoint hashes, a missing parent at admission, a query against an old snapshot, incomplete/truncated/trailing bytes, duplicate identities, forward parent and invalid selected-parent witness. No online queries, keys, signer or balance access.

Reproduce from this directory with the merged BLOOD-KASPA source modules available as siblings, the official upstream v2.3.0 source tree (`2607c4629fe3eddad4e957247c6955358fc96e04`), `blood`, `rustc` and the native Blood compiler dependencies on PATH:

```sh
python3 verify.py --rust-root /path/to/rusty-kaspa-v2.3.0
```

The verifier stages the exact merged Blood sources into a throwaway package and checks their hashes and the upstream oracle/fixture bytes. No network or system installation. See `verification.txt` for the actual run.

**Boundary:** 128 vertices, complete parent history, fixed snapshot, local interval numbering and rebuild, not upstream's incremental numbering, persistence or pruning. The index stores copied 32-byte identities and a flattened cover list; hash resolution is a linear scan. The underlying bounded ancestor table uses quadratic space and can require cubic time. Internally consistent BGDAG010 bytes are not an authenticated checkpoint: the producer must verify block identity and consensus before this index can be authoritative. No live peer, node-service wiring, full DAG validation, or independent TN10 sync is claimed.

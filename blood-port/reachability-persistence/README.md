# Canonical replay-based reachability snapshot

A bounded Blood storage image encoder/decoder for the integrated moving-root selected-parent interval and DAG future-covering index. The image carries authoritative replay operations (including every admitted direct-parent list and selected parent), redundant interval/FCS witnesses, and a SHA-256 corruption digest. Restore reconstructs the entire index using the actual integrated Blood algorithms and **never trusts serialized interval, root, height, counter or future-covering witnesses as runtime state**. This is a local byte codec, not the Rust database format, durable disk or crash-safe WAL, authenticated consensus commitment, live node, or operational wallet.

## Source lineage

Pinned reference Rusty Kaspa v2.3.0 commit 2607c4629fe3eddad4e957247c6955358fc96e04:
- [Reachability tree](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/reachability/tree.rs), [reindex algorithms](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/reachability/reindex.rs), [interval](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/reachability/interval.rs) and [extension](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/reachability/extensions.rs) semantics, and [FCS/queries](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/reachability/inquirer.rs).
- `tree.blood`, `interval.blood`, `dag.blood` are independently tested Blood `reachability-integrated` sources copied unchanged except namespace (`kaspa.reachabilitypersistence`). Their original SHA-256 respectively 11d20cd224e0f1f8decbcd2f9ec45e8bc9688f6d9c5bd050c48637e23cbf957c, f284535a963aa43fd3bfc2c087feca7e78ac62edc75fb7cd8d696799a8763580, 7159f976801a2256e298e161dddbae5402eeb9e0c987e61b1432a4a751cbba5a. `tools/reference_tree.py` is the separately developed recursive Python oracle, SHA-256 451ff61023ba3545dbf72123d0454425c7eb56f3b56d2d3a5f20119a02bcdb72.
- The image envelope and replay format are **new local lab design**, not a port or interoperability claim for Rusty Kaspa RocksDB tables.

## State and image semantics

`create(initial,depth,slack) -> Option<Store>`, valid positive bounded policy/interval. The tree cap is 128 known rows, max interval capacity 2^24, depth 1..128, slack 1..2^24. The event log cap is 512, snapshot bytes capped at 65,536. No deletion/pruning, orphan/missing ancestor support, production unlimited interval capacity or externally supplied selected-parent verification. The store holds private integrated index and accepted operation tape.

`insert(mut store,selected_parent,complete_direct_parent_rows)` normalizes direct parents to ascending row IDs, then requires an actual known distinct antichain containing the selected parent. The complete sorted list is recorded only after success. Sorting is immaterial to this graph admission's membership/interval behavior; tree child insertion order and effective root movement order remain significant and are retained. `advance(mut store, candidate_hint)` checks actual moving-tree root decision; records only successful **effective** hints that change root, never accepted no-ops. A failed operation, invalid graph input or event/row capacity rejection leaves snapshot bytes unchanged. Accepted no-op hints remain allowed at log limit. Root hints are candidate IDs, not independently validated consensus virtual sink selections.

Read-only getters expose selected parent, sorted direct parents, root, row count, event count, intervals/heights, ordered FCS, stats, actual tree/DAG interval ancestry, and explicit integrated all-pairs verifier. They copy data; no public mutation of derived fields. Actual query uses interval containment and FCS binary search, not the input closure fallback.

### Wire format: KBRCH001

All multi-byte fields unsigned little endian. Magic is exactly 8 ASCII bytes. No pad, flexible field length, unknown version or trailing data.

| Field | Width |
|---|---:|
| `KBRCH001` | 8 |
| Effective event count | u16 |
| Initial interval start, end | 2 × u64 |
| Depth | u16 |
| Slack | u32 |
| Event records in accepted operation order | as below |
| Derived row count, current root | 2 × u8 |
| Counters: normal, before, after, root-funded, shifts, moves | 6 × u64 |
| Derived witness per topological row | as below |
| SHA-256 of **all preceding bytes** | 32 |

Insert event: tag `1`, selected row u8, parent count u8 then exactly count sorted unique u8 direct-parent IDs. Hint: tag `2`, hint row u8. Witness: selected row u8 (origin encoded as 255), height u8, inclusive interval start/end u64, cover count u8, ordered u8 cover row IDs. For origin-only empty log, length is exactly 133 bytes. All row/index encodings are bounded by 128, except explicit origin sentinel 255. In-memory origin sentinel remains 65535. Even pessimistic maximum events/parent/cover entries remain below 65,536 bytes.

`snapshot` serializes canonical permitted log with version, initial parameters and reconstructed state witnesses. It appends SHA-256 (pinned Blood standard library), which catches corruption but is unkeyed and does not authenticate history or identify who wrote it. Canonical means one encoding for this exact normalized accepted history and its deterministic derived state; alternative valid histories can legitimately differ.

`restore`:
1. Reject out-of-range image length, wrong magic/version or mismatched SHA-256 before parsing.
2. Strictly bounded cursor parses initial configuration and event count; safe remaining-byte validation before reads. Reject unknown tags, missing/unknown/unsorted/duplicate parents, invalid selected rows, over-cap events/rows and redundant no-op hint records.
3. Replay every operation in a newly initialized private integrated index. Reject any invalid or failed event, even with recomputed digest. Run exact integrated all-pairs reachability verification.
4. Regenerate entire canonical body from rebuilt state and compare size and every byte against supplied body. This verifies all witness fields and exact layout/trailing-byte boundary without ever using them as authoritative data. If valid, return rebuilt state that supports exact continuation. Otherwise return None; no partial restore result, no disk deletion.

## Executed verification

Blood 0.0.22, approved staged Clang/LLD 19.1.7, no verdict cache. **25/25 VM and 25/25 native tests passed**. Compiler check clean; zero lint findings; deterministic generator --check passed.

- Independent Python struct.pack/SHA-256 wire encoder, recursive moving-tree interval reference, direct DFS graph ancestry and independent minimal off-chain future roots. Checks full wire bytes for tiny golden example, plus SHA-256 and exact byte lengths of 36 snapshots (37,608 total bytes; 1,318 witness rows, 1,753 recorded event entries across snapshots). Reopening verifies identical bytes and allows exact subsequent continuation independently compared to final oracle digest.
- Six original upstream small GHOSTDAG fixtures, 96 rows including origin/genesis, using expected supplied selected parents; six historical compressed attack/noattack public prefixes (64/96/128 rows; 576 total rows), using isolated upstream DagBuilder max-height/last-tie test policy; six synthetic antichain DAGs of 33 rows each including one high-u64 offset bounded interval. No GHOSTDAG calculation or historical compiled Rust parity claim. 852 accepted inserts/hints across 18 fixture histories, 317 effective root movements, 140 normal reindexes, 24 before/40 after reclaims (31 root-funded), 41 sibling shifts. 32 fixture reopen operations: midpoint for every history and final for all up to 64 rows; larger final snapshots are independently checked exact digest and full state verifier after continuation from midpoint.
- Full tiny independent golden byte array. Every byte in the small snapshot is mutated independently under original digest and all proper truncations rejected; trailing bytes and oversize images rejected.
- Mutate version, policy, event count, opcode, row/parent IDs, order and hint records; deliberately recompute SHA-256, then reject malformed and no-op noncanonical history. Mutate root/counts, selected parents, heights, interval endpoints, FCS count/entry and append/truncate witness, recompute digest, reject direct corruption despite valid checksum.
- Parent normalization, direct parent recovery, exact continuation on original vs restored bytes, rejection rollback, event cap exercised using 502 effective alternating root moves after 10 inserts (512 recorded events), snapshot and restore at cap, rejected additional movement/insertion and accepted omitted no-op. Origin-only 133 bytes exact minimum, exhausted interval rejects append and restore remains valid.

No authenticated history guarantee: an adversary who generates another fully valid replay and recalculates its witnesses/digest can create another valid image. No production database, fsync/WAL/crash recovery, durable lock or transactional disk guarantees. Next gate is turn the bounded codec into a persisted store with audited atomic checkpoint/journal, then support prune/delete and production capacity/scalability independently.

Reproduce with existing approved compiler/native toolchain:
~~~sh
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
export TMPDIR=/existing/writable/scratch/reachability-persistence-temp
mkdir -p "$TMPDIR"
PYTHONDONTWRITEBYTECODE=1 python3 tools/generate_vectors.py --check
DB=$(mktemp -d "$TMPDIR/db.XXXXXXXX")
blood --db "$DB" check
blood --db "$DB" test --engine vm --timeout 120
blood --db "$DB" test --engine native --timeout 120
blood --db "$DB" lint
~~~

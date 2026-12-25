# Materialized UTXO state transition — Blood 0.0.22

Experimental offline reference model of a **prevalidated** consensus UTXO-set diff. Pure Blood, capability-free, no native database, network, signing, wallet, cryptographic key handling or real funds. This module does not calculate UTXO diffs from transactions, implement Rust's full DAA-aware diff algebra, validate consensus, authenticate a state root, or calculate MuHash.

## Contract

- `Record` contains a raw 32-byte transaction ID, full u32 output index, full u64 amount and accepting DAA score, u16 script version, script byte vector, coinbase boolean and optional 32-byte covenant ID. These are data fields, not validated transaction semantics.
- `from_rows` rejects malformed widths and duplicate outpoints, then constructs a private State snapshot. `count` and `get` query the state (get copies the row; malformed-width lookup returns None). `equal` compares extensional state by outpoint and all metadata, independent of vector insertion order.
- `Diff.remove` and `Diff.add` each contain unique outpoints and their full expected old/new values. `apply` validates every row and limit against the same immutable base, then removes all removals and inserts all additions in a newly owned State. Missing (including previously spent) removal, mismatch of any old metadata, duplicate operation in either collection, and adding over an existing unremoved output are typed errors. An error cannot publish or mutate any portion of the base.
- **Do not reject all cross-collection intersections.** Explicit removal and re-addition of the same outpoint represent changes in acceptance context. The pinned Rust tests demonstrate differing DAA scores under one outpoint. This model allows that replacement when the full old row matches exactly, regardless of new score; it also follows materialized storage behavior for an explicitly supplied identical replacement. It does not diagnose canonical/redundant diffs or determine whether a replacement is valid under consensus rules.
- `revert(current, diff)` performs the same validated transition with add/remove reversed. Provided the state is the result of that diff and no later changes occurred, it restores all old values and removes all newly added values. A caller must retain the exact old values and establish correct predecessor/chain identity and reverse ordering separately. Disjoint later changes are not tracked by a revision ID here. A stale/conflicting reverse may be refused, but success is not proof of correct chain ancestry.

The input validation above is deliberately stricter than the actual Rust store's key-delete and key-put operations, which rely on upstream validated diff construction. It is a defensive adapter contract, not a replacement for consensus validation or an exact reproduction of upstream error variants. The model uses a full cloned snapshot for successful operations and no mutation on errors; the future persistent adapter must instead provide one atomic durable commit and ensure caches and readers observe complete old/new state. All related virtual-state, UTXO commitment, selected-chain and pruning updates must keep their required atomicity. No disk-level transaction behavior is tested here.

## Bounds and complexity

Lab-only caps: 1,024 state rows, 256 rows on each diff side, at most 65,536 script bytes per row. 8 MiB total stored variable-length payload per state, and 8 MiB combined payload across both diff sides. Payload counts only transaction ID/script/covenant bytes; these are explicit logical resource ceilings, not total allocator/RSS limits or Kaspa protocol constraints. Checks precede allocation of the new snapshot. Caller-created input buffers, original state, new state and temporary clones can coexist. This implementation uses linear row search and pairwise duplicate checks (quadratic in the bounded row counts). It is not a scalable node backend. Physical DB key ordering and value serialization are covered separately by the storage-codec/storage-value labs; this prototype uses duplicated record fields and does not import those packages yet.

## Exact upstream reference (archive v2.3.0 baseline)

- `consensus/core/src/utxo/utxo_collection.rs`: UtxoCollection is keyed by TransactionOutpoint; DAA score contextual operations are distinct from key identity. Archive SHA-256 `8bf2e12bf10bb890a9b6ababdd49cb44eb74e1789a6e2c4aaede97f30c28ade7`.
- `consensus/core/src/utxo/utxo_diff.rs`: ImmutableUtxoDiff, ReversedUtxoDiff (swaps added/removed), with_diff_in_place, diff_from. `test_utxo_diff_rules`, case "first add in this, second add in other" yields a remove+add on one outpoint with different scores. The Blood regression uses upstream values 10/20 and DAA scores 0/1 as a materialized transition, not a rerun of upstream diff_from. Archive SHA-256 `f4b41e69c9a5d9e6f4230ccbb1a08af2516914e3887dbc298f2cf82110ced3d6`.
- `consensus/core/src/utxo/utxo_view.rs::ComposedUtxoView::get`: added first, removed means absent, then base. On a valid materialized transition this means new records win over explicitly removed old records. Archive SHA-256 `f25664da8144427d2fbf350704283ce768302552c87c036b77e989bb2d37ccd7`.
- `consensus/src/model/stores/utxo_set.rs::DbUtxoSetStore::write_diff_batch`: stages removal keys, then addition values in one batch. Archive SHA-256 `28c859a95045f1d87654ee8daa819295a045f3e080524899575256b6eac0b80f`.
- `consensus/core/src/tx.rs::TransactionOutpoint` and `consensus/core/src/utxo/utxo_entry.rs::UtxoEntry`: all logical key/value fields. Entry source SHA-256 `beb798ab249fc407920869f77fccc6d0c9afaf871fe0d6ab0f715db1171e4263`.
- `consensus/src/pipeline/virtual_processor/processor.rs::commit_virtual_state`: virtual UTXO diff, virtual state and selected-chain updates all committed together under retained locks. Archive SHA-256 `dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb`.

## Verification

Run:
```
blood test --engine vm
blood test --engine native
blood check
blood lint
python3 verify_transitions.py /absolute/path/to/blood vm
python3 verify_transitions.py /absolute/path/to/blood native
```

Observed: 17/17 checked-in tests in both VM and native lanes; check OK; no lint findings. Includes mixed add/remove, reacceptance, exact state restoration, rejection of duplicate/missing/previously spent/wrong old metadata, no unremoved-output overwrite, late failure atomicity, separate keys by index, returned-copy independence, full u32 index, sequence rollback, identity, malformed length, diff/state row cap, aggregate payload cap and exact row-cap replacement.

Separate deterministic Python dictionary oracle yielded 24/24 generated tests per lane, with 72 forward transitions and 72 reverse transitions per lane, checking expected full state against an independently computed dictionary after every step and restoring original state. This is independent fixture generation and comparison, not an executed Rust consensus or RocksDB oracle.

Next: reuse the storage codec types, build a bounded logical store with an independent Rust-oracle harness, add validated diff composition with DAA dimension, authenticated state/revision pointers, transaction-to-diff creation/validation and state commitment checks. Disk-backed atomicity and fault injection remain entirely separate gates.

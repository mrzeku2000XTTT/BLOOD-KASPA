# SMT score-index storage keys and pruning ranges

This read-only Blood module plans one range operation used by the Rust Kaspa v2.3.0 SMT store. It does not open RocksDB, write or delete data, sync a node, or make consensus decisions.

For the upstream score-index database prefix 74 (`0x4a`), Blood encodes and strictly decodes the 42-byte normal key and its 46-byte IBD-batched form. The score is stored as big-endian `u64::MAX - blue_score`, followed by the entry kind (0 leaf update, 1 structural), 32 hash bytes in their original order, and optionally a little-endian 4-byte batch ID. The optional **zero** batch ID remains distinguishable from a non-batched key.

`prune_range(cutoff)` produces the same [inclusive start, exclusive end) delete bounds as the upstream DB writer: a full normal seek key at the cutoff, kind 0 and zero hash, through (but not including) the one-byte next table prefix 75. Thus the cutoff itself is included, both entry kinds and batched entries are covered, and newer scores are retained. `would_prune` is a dry run for one well-formed key. It rejects the wrong prefix, unknown kind, and invalid lengths. This is intentionally stricter than the upstream *prefix* read accessor that ignores trailing bytes; it is not a general RocksDB delete emulator for corrupt data.

## Reproduce offline

Use Python 3, Rust 1.95.0 and Blood 0.0.22. Supply a local checkout of [kaspanet/rusty-kaspa at 2607c462](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04). No fetch or installer is used. 

```sh
KASPA_RUST_SRC=/path/to/pinned/rusty-kaspa ./test.sh
```

The runner compiles the exact extracted upstream `DbScoreIndex::delete_range`, `ScoreIndexKey::{new,seek_key}`, `BatchedScoreIndexKey::new`, `ReverseBlueScore::new`, kind and `repr(C)` declarations. It verifies all four upstream file SHA-256 pins first. For a standalone executable without RocksDB or zerocopy dependencies, the harness substitutes byte-array implementations for the fixed hash and endian wrappers, size-asserted byte views for zerocopy, and a recording writer for the real database writer. These are explicit harness adapters, not a full upstream crate integration.

The Rust executable emits 12 upper-bound fixtures and 48 stored keys tested at three adjacent cutoffs each (144 decisions). Tests cover score zero and maximum, byte/word boundaries, leading zeros, upper-half unsigned scores, normal/batched form, non-symmetric batch bytes, both kinds, and malformed keys. Generated Blood expectations must exactly match the checked-in fixtures. `test.sh` runs Blood check, lint and VM tests; `BLOOD_NATIVE=1` optionally runs the native backend when the toolchain is available. Test caches live outside the repo.

This is separate from the project's archival pruning checkpoint journal. The module is not currently called by that journal, and makes no claim of a full database or durable-deletion implementation.

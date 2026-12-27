# Qualified archived SMT and UTXO joint image

A source-only extension to `blood-port/archive-qualified-smt-batch`. It adds a physical, single-writer archival acceptance boundary, not a current-node import path. The earlier package constructs exact versioned SMT rows but refuses physical publication. This extension builds a separate opaque `ArchiveImagePlan` only after its original qualification succeeds. It does not change any prior package or make its existing current-write refusal succeed.

## Code and API

* `prepare_archive_image(n, q, v, claim)` calls the existing qualified SMT/consensus pipeline; consumes the same sealed UTXO predecessor, re-evaluates child 660's body, and byte-encodes the entire resulting active UTXO snapshot. A batch or header claim alone cannot authorize this API.
* `commit_archive_image(path, plan, 657|660)` publishes only in that order or as an exact idempotent retry. It uses one stable atomic file replacement for the active UTXO state, archived tip identity, UTXO commitment, sequence, and all branch, lane, score-index and metadata versions for the two known blocks. It checks the whole previous image before advancing. An unrecognized, corrupt, newer or partially written previous image is never overwritten. A failed stable write is deliberately reported as **commit unknown**; reopen before taking further action.
* `reopen_archive_image` bounds a no-follow regular-file read and validates the exact context and independent component digests before returning a typed read-only view. `archive_image_utxo` returns a decoded UTXO record by outpoint. `archived_lane_metadata`, `archived_leaf_update` and `archived_lane_tip` handle original Kaspa key layouts (including inverted big-endian version scores). `archive_image_kv` can read the individual historical physical key/value pairs.
* Format: 8-byte application/version magic, little-endian u64 archive row, 32-byte block ID, UTXO commitment and sequence, u64 active snapshot length, the full length-framed original sorted UTXO rows, followed by one or two separately length-framed versioned SMT batches. There are no runtime status writes, live chain pointers, wallet operations, hidden RPC calls or network access. This is not a RocksDB file.

## Reproduction

With the submitted files beside one another, the complete BLOOD-KASPA checkout at `af165877c1a14147f301f0ef1d7136371c74806b`, Python 3, a Linux host able to create isolated user/network/PID namespaces, and the offline Blood 0.0.22 native build toolchain on PATH:

    python3 verify.py --repo /path/to/BLOOD-KASPA --work /new/private/test-root \
        --blood /path/to/blood --receipt /path/to/output.json

The test root **must not exist**; the harness creates it and a private compiler database there. `stage.py` verifies the unchanged frozen source ledger of its parent before adding source to this staging copy. `oracle.py` generates **all checkpoint bytes separately from the new Blood writer**, replaying the original public Custom450 archive to row 660 and deriving the complete canonical sparse tree from the original lane evidence. Each stream must match the digest previously obtained from the compiled Rust `SmtProcessor::build` and `SmtBuild::flush` reference. The Rust reference was not recompiled on this pass. No raw block, generated fixture, compiler, executable or database is part of the package.

Test coverage distinguishes:
1. VM and native pure checks on both authentic row streams, including wrong version and modified bytes.
2. Full native consensus qualification, initialization, advance, idempotence, wrong-first-generation and downgrade refusal; changed state, sequence, ID, SMT and truncation controls; no repair-by-overwrite.
3. A fresh native process reading old and new data by original typed keys; full images independently checked byte-for-byte in Python.
4. Actual Linux SIGKILL of the isolated writer group after **acknowledged base publication** and before the next transaction, followed by a new native process checking the base, advancing and agreeing with the independently generated final file. It is not a mid-write/power-loss or concurrent-writer test.

## Evidence boundary

Custom450 is explicitly skip-PoW. This package supports **two fixture-qualified historical block versions**, not unrestricted block ingestion, a full cache, production RocksDB migration, a proof of public sync, or authority to import current Testnet-10 data. The atomic replacement contract assumes a trusted private directory, serialized writers and a filesystem honoring stable rename/fsync. The native suite handles the large host-backed state; the VM checks the pure canonical batches only. Full bodies are not revalidated for every block from genesis in Blood in this package. The independent Python oracle replays genesis to derive the expected active states.

# Native Blood atomic UTXO / virtual-state snapshot primitive

Offline laboratory persistence built with the actual Blood 0.0.22 runtime. All inputs are synthetic public bytes; no real node database, wallet, keys, signing, network or funds. This is a **single-file bounded snapshot replacement**, not a WAL, general-purpose database, RocksDB-compatible file format, authenticated state commitment or full consensus validator.

## Purpose and upstream mapping

Rusty Kaspa's virtual processor commits the accumulated UTXO diff, virtual state and selected-chain changes together. This primitive exercises the same atomic multi-store boundary using explicit prefixed row keys and opaque value bytes. It is intentionally small and designed to expose recovery/error contracts before implementing a high-throughput disk backend.

The pinned Rusty Kaspa v2.3.0 archive source:
- `consensus/src/pipeline/virtual_processor/processor.rs::commit_virtual_state`: one WriteBatch, locks retained through write, containing UTXO diff, virtual state and selected-chain changes. SHA-256 `dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb`.
- `consensus/src/model/stores/utxo_set.rs::write_diff_batch`: deletes then inserts; compressed UTXO key uses raw 32-byte transaction ID and minimal 1–4-byte LE index. SHA-256 `28c859a95045f1d87654ee8daa819295a045f3e080524899575256b6eac0b80f`.
- `consensus/src/model/stores/selected_chain.rs`: selected-chain hash/index maps and highest-index singleton updated through the batch. SHA-256 `cc6d6ec4e8d4790c62bd7e844b5cadf044b6a7c32bb679930f6518b99815070f`. `consensus/src/model/stores/mod.rs::U64Key` uses **little-endian** u64 keys (not big-endian; archive SHA-256 `eb09898a2c48b9d0dd3caff18a3df98ea94f7453915108beb4ecf04b6d004fd4`).
- `consensus/src/model/stores/virtual_state.rs`: current singleton key has suffix 1, legacy has none. SHA-256 `1151b8ccb2ea17e77d32dab746c7b00f13680300738d4863435bcceddc265d47`.
- `database/src/registry.rs` prefix registry. Archive SHA-256 `d5b950840bae5aa1a23ab2abb0822a9b6f8ed98249882b342eb6cc7ef11db0f8`.

Allowed input row key shapes: 27 + actual canonical UTXO key; 20 + 8-byte chain index (value width 32); 21 + 32-byte hash (value width 8); singleton 22 (value width 8); current virtual-state key [28,1] (nonempty opaque value). Prefix order is raw binary lexicographic, not numeric order of LE index keys. The UTXO value length must be at least 27 bytes and all values at most 65,596 bytes. This is a *shape and bounds check only*, not a semantic decoder; UTXO value bytes must be validated and canonicalized by the separate storage-value/utxo-state layer, and full virtual-state serialization and cross-store invariants must be independently implemented. Synthetic host test virtual-state rows are deliberately opaque markers; actual UtxoEntry test value matches the pinned POST_TOCCATA_NONE fixture. Padded UTXO key aliases that Rust's decoder can read are intentionally rejected on this snapshot writing boundary. No legacy virtual-state key migration.

Direct relative `.Path` import from adjacent storage labs was attempted but Blood's package resolver requires a common-ancestor declared workspace. This isolated package therefore validates physical key shape and stores opaque bytes rather than duplicate the earlier parsers. A later workspace integration must use the existing exact codecs and UTXO-state model; none is claimed here.

## API and commit semantics

`initial(rows)` builds validated privately owned revision-0 snapshot; canonicalizes binary key order and rejects duplicates. `get` returns a value copy. `encode`/`decode` round-trip the bounded, checksummed snapshot. `stage(base,expected_revision,batch)` verifies exact predecessor revision, unique remove keys and unique add keys, exact full old bytes of every removal, no overwrite unless explicitly removed, bounds and future revision. It either returns a complete new immutable snapshot or a typed error; no mutation of base. Reacceptance of an outpoint uses explicit old row removal then new row insertion. Adding and removing multiple stores does not by itself prove that their values correspond to the same accepted block: upstream consensus driver must validate the entire bundle.

`create(path, rows)` only accepts an absent path. `commit(path, expected_revision,batch)` reopens the exact current snapshot, stages all changes, and replaces it once. `reopen(path)` uses `std.sys.Fs.read_regular_bounded_nofollow` before decoding, so a missing/oversized/unreadable/nonregular/symlink target is a read error, corrupt readable bytes are refused, and no automatic repair or fallback occurs.

Publication invokes **`std.sys.Fs.write_durable(path,bytes,std.os.SyncMode.Stable)`** from the pinned release. The standard documentation describes exclusive sibling temp, write-all, stable file sync, close, rename, parent-directory sync. All publication I/O failures return **CommitUnknown**, including errors after rename; caller must reopen and compare exact candidate/old bytes and revision to reconcile before proceeding, never assume failure means no write and never blindly retry. This primitive serializes by *contract*: one writer at a time, private owner-controlled directory and ancestors, all callers obey that contract. Revision checking is not a process lock or distributed compare-and-swap. Concurrent/hostile writers, directory aliases, mutation during read and storage faults beyond the model are outside this guarantee. File mode in SystemFs write_durable is 0644 masked by umask, so isolate directory access; no private user records in this module. The native symlink test covers final-component refusal, not hostile ancestor paths.

## Local snapshot byte format and limits

Magic 8 bytes KBP10DB!, format version 1 byte (currently 1), revision LE u64, row count LE u32 (header = 21 bytes). Each row is key-length LE u16, value-length LE u32, exact key bytes, exact value bytes. Sort keys in strictly increasing raw byte order. Footer is IEEE CRC32 of all previous bytes as LE u32. Decoder validates signature/version, framing, size, count, complete checksum, canonical order, exact end, and allowed key/width shape. CRC32 is an accidental-corruption detector, **not** authentication, a pruning commitment, malicious tamper defense or a consensus hash.

Caps: 1 MiB complete encoded image, 256 rows, 128 rows per batch side, at most 65,596 bytes per value and 1 MiB framing-size subtotal per batch side. These are lab limits, not Kaspa limits or exact process RSS. Caller-owned input vectors, staging copy, output image, checksum buffers and original snapshot can coexist. Linear key searches/insertion sort and full-image rewrite are bounded but not scalable; do not use as a full node's production storage engine.

## Executed verification

Actual Blood 0.0.22 compiler and staged Clang 19 native toolchain. From this package:
```
blood test --engine vm -k codec
blood test --engine native --timeout 90
blood check
blood lint
python3 verify_images.py /absolute/path/to/blood vm
python3 verify_images.py /absolute/path/to/blood native
```

Observed:
- 7/7 pure codec VM, 12/12 total native, check OK, 0 lint findings. Host-effectful tests belong to the native lane, so full VM run is not expected to execute them.
- 24/24 additional independent Python expected-image fixture tests in each engine: sorted binary keys, struct.pack, IEEE zlib CRC32; no Rust process or actual DB. Includes 0/255/256/max u32 key index boundaries and current None/Some UTXO fixture values.
- Codec one-bit change at each byte offset and every truncated prefix rejected; also bad magic/version/count/width/namespace and appended garbage tests, including malformed records with recomputed valid CRC. Batch conflict/error, strict duplicate check, revision exhaustion, resource bounds and canonical round-trip.
- Native real filesystem test in process-isolated TempDir: absent-file initialization, existing-file refusal, expected-revision check, complete multi-store commit, native reopen, deliberately corrupted fixture refusal, failed commit preserves corrupted bytes (no auto repair). Another native test refuses final-component symlink and preserves target.
- Native simulator uses the actual create/commit/reopen implementation with std.sys.SimFs and std.sim.Disk. The pinned built-in cut sweep traversed **5 mutating edges** before/after each and post-completion: **176** seeded crash/recovery checks passed, recovered image byte-for-byte old or new in every case. Separate test of 32 seeds requires a successfully acknowledged Stable commit to survive as strictly the new complete image. Synthetic ENOSPC on sibling write returns CommitUnknown; simulated restart recovers original complete image.
- No real power-cut/device testing, process-kill race, actual multi-thread writer locking, real DB interchange, WAL replay/compaction, or full Rust byte/state parity executed. Simulator's assumptions and posix test behavior do not prove hardware durability. Blood's pre-alpha runtime/compiler and its storage libraries still need independent review.

## Next gate

Integrate the three existing UTXO packages and actual virtual-state/selected-chain serializers in one declared workspace; use versioned state and checked predecessor/commitment validation to construct batches rather than accepting opaque rows. Add driver-controlled single-writer process locking, stale/recovery reconciliation by exact expected image, native subprocess-kill/real filesystem failure tests. Then replace full-image write with a scalable transactional engine (or WAL/compaction layer) with the same immutable semantics, differential tests against Rust on controlled synthetic public state, resource budgets, and crash recovery before any actual node use.

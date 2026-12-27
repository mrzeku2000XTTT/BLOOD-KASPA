# Durable versioned UTXO-diff migration (isolated native Blood)

This runnable integration connects the released versioned UTXO-diff planner/value codec to the existing Blood storage journal. Two independently derived physical key/value images, not an in-memory success flag, must agree before the journal publishes anything. **Not** a RocksDB migration tool, a daemon feature, an on-chain UTXO-set update, or current synchronization authority. Never use with a live database.

## What changed

- **Existing authority:** `utxo-diff-versioned-batch.prepare` must admit each distinct logical hash as an explicitly migratable, unambiguous legacy diff; it calls the established legacy decoder/current encoder. Its sealed plan and its exact inverse are used directly; ordinary reads never migrate. The high-level Rust delete+insert methods are not claimed to authorize this change.
- **Real disk integration:** Start from the native journal's complete recovered snapshot, convert to the previous typed physical image, bind the supplied full generation, validate the approved target and stage the physical old/new rows through the existing persistence engine. The planner deletes current (possibly absent), deletes legacy, and puts current. The journal's net batch drops no-op deletes but preserves the exact physical outcome. Only the existing journal's stable-sector append writes the result; a fresh replay must return the same complete snapshot. Independent Python reconstructs the full checkpoint and complete physical WAL bytes.
- **Scoped schema:** The original persistence codec deliberately *rejects* prefix 25. The build pins all upstream files and explicitly binds the isolated codec to checkpoint magic `KBDIFDB1`, adds allowance for prefix 25 + 32-byte hash + optional one-byte suffix, and exposes a cloned physical row view. Other accepted shapes are unchanged so unrelated rows remain byte-preserved. Unknown suffixes can remain opaque but an overlapping suffix prevents migration. Checkpoint magic prevents this from opening the existing virtual-state format. All actual journal encoder/decoder/fsync/recovery code is byte-identical in the normal build. No writes are made to the source checkout.
- **Rollback & restart:** Undo requires an external copy of the *approved original* snapshot plus the source and target generation pins and same logical hashes. Its inverse restores old bytes, including arbitrary original map order. The revision advances; equal original content does not allow an old plan to run again. Export a pinned complete witness before advancing if you need future undo. Seed accepts revision zero only. A later migration can source its witness directly from the existing journal.
- **Interrupted writes:** An incomplete final frame permits inspecting the *previous complete prefix*, explicitly marked incomplete. Ordinary append, checkpoint, and witness export are blocked. No silent truncation or blind retry. Explicit test-only reconciliation requires the complete-prefix generation, digest of the entire quarantined WAL, and an acknowledgement flag. Before discarding, preserve raw evidence and reconcile any external acknowledgement. A fully intact last frame discovered on restart is already applied even if the dying caller did not see success.

## Reproduce

Use the public Blood port checkout at `af165877c1a14147f301f0ef1d7136371c74806b`, the original Rusty Kaspa v2.3.0 checkout at `2607c4629fe3eddad4e957247c6955358fc96e04`, Linux with private network namespaces (no external network), Python 3, Blood 0.0.22 and a supported local native compiler. Run:

    BLOOD=/absolute/path/to/blood ./verify.sh /path/to/BLOOD-KASPA/blood-port /path/to/rusty-kaspa NEW_UNUSED_SCRATCH

If a local Rust compiler compatible with the original reference extraction is available, set `RUSTC=/path/to/rustc` to recompile the original queue differential too. This run re-extracted the exact pinned code from five original source files and verified all seven extracted-source hashes and all 11 previous queue fixture comparisons against the existing original receipt; it did **not** rerun a Rust compiler. No Cargo downloads are required.

Observed: no Blood lint findings; 5/5 VM and 5/5 native-release tests. Independent test supervisor: 194 normal native process invocations (87 successes, 107 expected refusals) plus **18 real SIGKILLs**, one after *each* successful sector-stable write of both a forward and inverse frame. The test-only probe adds a filesystem marker and wait immediately after the genuine `Fs.sync(...Stable)`. Fresh, uninstrumented native processes do all recovery. No syscall interposition or tracing permission is required.

Two different synthetic logical hashes with the same nontrivial original-fixture legacy value migrate together. Unrelated opaque unknown-version and singleton rows remain exact. Sixteen interrupted frames yield explicitly uncertain tails with unchanged complete generation; two fully written but unacknowledged frames reopen at the successor generation. Coverage includes fresh status, quarantine/explicit reconciliation, retries, wrong before/after pins, malformed/dual/unknown rows, duplicate IDs, stale/ABA refusal, missing WAL, mismatched checkpoint, complete CRC corruption, later-revision export, migration, checkpoint and undo (0→1→2→3→4). The same complete forward/inverse WAL digest across independent encoders is in `PROCESS-RECEIPT.json`.

## Native CLI, authorized private lab paths only

    diff-lab seed private-dir revision0.snapshot base-generation
    diff-lab status private-dir
    diff-lab export-witness private-dir current-generation > preserved.snapshot
    diff-lab migrate private-dir --from-journal source-generation target-generation hash32 [hash32...]
    diff-lab undo private-dir preserved.snapshot source-generation target-generation hash32 [hash32...]
    diff-lab checkpoint private-dir current-generation

A path to a witnessed snapshot may replace `--from-journal` on migrate. All pins/IDs are lowercase 64-digit hex. Callers must already possess expected source/target generation pins from a trusted independent calculation; the API does not self-authorize. Codes: 0 success, 2 usage, 4 missing/corrupt input, 5 binding/plan refusal, 6 incomplete-state refusal, 7 I/O/uncertain commit. Some uncertain failures may have written bytes; inspect rather than retrying. The uncertainty is a fact about the caller, not permission to overwrite durable data.

**Limits:** single writer, restrictive directory with trusted paths, no hostile races/aliases, no multiprocess locking. Our cap is the intersection of journal and planner bounds (64 physical rows and 16 distinct migration IDs, 65,596 bytes per stored value, 1 MiB snapshot); 64 WAL frames before checkpoint. Digest bindings detect accidental/wrong data; they do not confer consensus authority. These are process termination tests of a local Linux filesystem in a network-isolated namespace, not device power-failure tests. The original operational startup pipeline, real RocksDB columns, caches, hardware durability, online migration/coordination and current network state remain untested.

# Read-only selected-chain SMT score-index evidence

For a recovered **lab snapshot**, ask a precise question: “Does this normal leaf-update physical key belong to the selected historical block and fall inside the upstream score-index range at this cutoff?” The result never authorizes a write. No RocksDB or node is opened.

* `open(checkpoint, wal, expected_revision, expected_image_sha256)` runs the existing snapshot decoder and journal replay. Unknown/incomplete tails fail closed. The final revision and SHA-256 of its canonical snapshot image must match the expected external witness; the highest selected index must resolve through both forward and reverse rows. The caller must obtain that digest independently, not trust the journal to attest to itself. This binds the **recovered image**, not a unique WAL history. Caps are 64 KiB checkpoint and 128 KiB WAL.
* `review(view, index, transition, canonical_header_bytes, key, cutoff)` resolves the selected child and predecessor in both directions on that image. It takes the existing opaque KIP-21 `active_sequence.Transition`, not a caller-filled receipt. The existing canonical parser and public header-hash implementation check the header identity, computed sequence commitment, blue score, DAA, timestamp and direct-parent membership. The decoded physical key must be the normal 42-byte LeafUpdate key for that exact block and blue score, the transition must have produced at least one update, and expiration cases are rejected. The unchanged PR1 range planner then classifies the key. `range` exposes the actual inclusive/exclusive boundaries; `included` is a diagnostic, **not** permission to delete.
* Uses existing Blood storage-journal, utxo-persistence, active-sequence-state, sequence-commit, header-parser and storage-state-lab. Package metadata grants Fs to the old journal/persistence dependencies because they contain other file APIs. Neither new function has a filesystem effect or accepts a path. Prefix 74 keys are not inserted in the UTXO snapshot, whose strict allowed prefixes remain unchanged.

## Evidence

Rusty Kaspa v2.3.0, commit `2607c4629fe3eddad4e957247c6955358fc96e04`. `consensus/smt-store/src/processor.rs::flush_score_index` writes normal LeafUpdate records using the current blue score and block hash if updated lanes exist. The verifier checks that file's SHA-256; it does not execute the full processor. It uses the existing source-pinned Rust key/range extractor (upstream constructors + delete-range method with a recording writer and fixed-layout adapters), and separately compiles a Rust harness for the actual archive IDs and scores. No Rust is called by the Blood bridge.

The original public Custom450 skip-PoW archive, not TN10, supplies canonical headers for genesis, rows 1 and 5 (selected chain), and row 2 (competing sibling). SHA-256 of compressed source: `b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`. The existing source-pinned active-sequence fixture supplies the inputs, and Blood recalculates the transitions. Rows 1 and 2 have the same score **and sequence commitment** but distinct block IDs. They must not be interchangeable.

The lab constructs a **projection**, not a captured DB dump: revision 0 names genesis and row 1; one actual in-memory journal frame extends it to row 5 at revision 1. An independent Python encoder pins the complete recovered image to `da386c11b3262d27f5a780a03a6ae6ba309066049fc95c4184a8a8bc5e35a57b`. Row 1's score is 1; it is excluded at cutoff 0, included at 1 and 2. Row 5's score is 2; it is excluded at cutoff 1, included at 2 and 3. Each of the six comparisons checks the exact physical key and exact Rust range boundaries as well as the verdict.

The bridge rejects stale or wrong image pins, corrupt checkpoints/WALs, wrong checksum-valid starting snapshots, partial final frames, contradictory reverse-index mappings, a valid sibling header with the same declared sequence, a wrong transition commitment, altered score bytes, and structural, batched or malformed keys. A rotated checkpoint opens with the same recovered image pin. The ordinary-node range covers more rows; refusing unsupported cases here does not change Kaspa's rules.

**Limits:** these are reconstructed physical keys, not observations of actual persisted SMT records. No lane value/max-depth, structural-row generation, batch import, version-history cleanup, full selected-chain or GHOSTDAG/PoW validation, active pruning/sync, transaction signing or funds. No runtime daemon hook or disk mutation. The next evidence gate is independently sourced key/value rows from the Rust store, including forks and expirations, before considering any writable integration.

## Reproduce

From this directory using Blood 0.0.22, Rust 1.95.0 and the compatible native compiler, with the official pinned source checkout already local:

```sh
python3 -B verify.py --rust-src /path/to/rusty-kaspa --blood /path/to/blood --rustc /path/to/rustc
```

The script uses a temporary workspace, compares fresh generated fixtures with the checked-in literals, runs Blood check and lint, then uncached VM and native tests. Native compilation needs the Blood-compatible clang/lld present on PATH. No network, feature activation or database deletion.

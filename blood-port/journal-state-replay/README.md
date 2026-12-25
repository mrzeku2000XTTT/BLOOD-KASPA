# Journal-backed UTXO state transition replay (Blood v0.0.22)

This package connects the already tested Blood logical UTXO diff adapter and
the bounded Blood filesystem journal, without changing either. It is a
synthetic/offline storage integration milestone, not a node, consensus
validator, RocksDB replacement, or migration utility.

## Sources and design boundary

Pinned Rusty Kaspa v2.3.0 references (in the supplied checkout):

- `consensus/src/model/stores/utxo_set.rs`: outpoint key serialization.
- `consensus/core/src/tx.rs`: UTXO entry and its serialization fields.
- `consensus/src/model/stores/selected_chain.rs`: reciprocal chain-index and
  chain-hash mappings, and highest-index value.
- `consensus/src/model/stores/virtual_state.rs`: virtual-state store and
  versioned key.
- `consensus/src/pipeline/virtual_processor/processor.rs`: virtual-state/
  selected-chain processing and database batch consistency.
- `consensus/core/src/utxo/utxo_diff.rs`: logical additions/removals.

The exact prior implementations in sibling packages
`storage-codec`, `storage-value`, `utxo-state`, `utxo-persistence`,
`storage-revision-replay`, and `storage-journal` are dependencies.
Their README files give the source anchors and detailed codec limitations.
No previous source was changed. The durable disk formats remain the lab-local
KBP10DB! / KBPWAL01 formats, not Kaspa database files.

## API and recovery

- `create(cp,wal,witness)` builds a canonical revision-zero snapshot from a
  complete logical UTXO/metadata witness via the actual prior replay adapter,
  then makes a durable journal pair.
- `plan(base, expected, old, diff, next_meta, reverse)` validates the entire
  old logical witness at the exact generation, uses the actual
  forward/inverse `kaspa.replay.prepare`, independently stages its batch with
  `kaspa.journal.encode_frame`, checks full after-image equality, and keeps
  the valid before/after snapshots, canonical WAL frame, and next witness in
  a private Plan. Reversal advances generation rather than rewinding it.
- `before_image`, `after_image`, `next_witness`, `planned_frame` expose
  copies for inspection. `restore_plan` reconstructs the same plan from a
  previously retained canonical preimage, expected generation, and logical
  intent/witness (including nonzero revisions). Keeping that receipt
  durably is the caller's responsibility; it is not stored by this adapter.
- `classify` and `inspect` replay the actual underlying WAL; compare complete
  canonical snapshot bytes including generation; and report BeforeClean,
  BeforeMatchingTail, BeforeForeignTail, AfterClean, AfterTail, or Diverged.
  Invalid or fully corrupt journals refuse, never become a clean result.
  Matching partial tail means only that every extant nonzero byte matches
  the planned physical frame and no data follows zero fill. A shared short
  prefix (even zero-only) cannot identify a transaction, so it is a
  **candidate**, not proof of intent or external acknowledgement.
- `commit` only appends at the exact clean before-image, verifies the actual
  returned after-image and reopens it. Exact clean after-image is recognized
  without appending again (image equivalence, not transaction-ID identity).
  Other generations/same-generation foreign images and any incomplete tail
  reject. NeedsCheckpoint and CommitUnknown propagate explicitly.
- `discard_candidate_tail` is a separate explicit step only after
  *caller-side external reconciliation*. It will not discard a foreign
  suffix, any tail after the intended after-image, complete corruption, or
  a divergent state. It verifies the exact clean before-image after durable
  truncation/checkpoint. It never routes a normal commit through discard.
- `checkpoint` accepts only either exact clean boundary; verifies the
  unchanged exact image on reopen. It delegates stable file replacement
  ordering to the actual prior journal rather than implementing a new
  persistence format.

## Verified

Reproducible harness:

```sh
mkdir -p /path/to/workspace-scratch/journal-tests
export TMPDIR=/path/to/workspace-scratch/journal-tests
# For native, configure the verified LLVM 19 stage / BLOOD_CC as appropriate.
python run_tests.py /path/to/blood vm
python run_tests.py /path/to/blood native
```

Harness copies the actual sibling source into a temporary declared workspace,
checks copied bytes against originals, prints SHA-256, and forces offline
compilation. No network resolution or external data. It runs
`blood check`, the package's test lane, and `blood lint adapter`.

Verified Blood 0.0.22 VM: **6/6 pure tests**. Native: **11/11**, including
real TempDir create/write/stable checkpoint/reopen, exact no-extra-write
retry, inverse revision, foreign and matching incomplete suffix refusal,
explicit permitted candidate discard, and rejection of unrelated
post-transition tail. Native simulator cut sweeps:

| Operation | Cut edges | State checks |
|---|---:|---:|
| Actual forward logical transition + durable WAL append | 10 | 336 |
| Actual inverse logical transition + durable WAL append | 10 | 336 |
| Actual checkpoint rollover | 10 | 336 |
| **Total** | **30** | **1,008** |

Each interrupted forward/inverse replay verified the complete old or new
logical witness with the correct generation, including matching partial-tail
classification, never a hybrid state. Checkpoint cuts retained the exact
new state. Pure tests also exercise same-generation foreign-image rejection,
stale/wrong/malformed preimage, restoration of identical frame bytes,
missing/extra witness rows, metadata-pair rejection, complete corruption,
and old-WAL/new-checkpoint recovery. Check and lint clean.

## Remaining limitations / next gates

- Inherits all prior caps, including a 256-row, 1 MiB snapshot, 128-row batch
  sides, 64 WAL frames and 8 MiB journal. Whole after-images make this a slow,
  small lab model, not a deployable node-scale storage solution.
- Single writer with private, stable canonical paths/parent directory is an
  explicit contract; no interprocess locks, concurrent mutation safety,
  path-alias confinement, or atomic two-name bootstrap. An incomplete initial
  pair is not silently repaired. All files used during tests were synthetic.
- CRC is an accidental-corruption check, not authentication. Simulated
  filesystem cut checks are evidence for that model, not hardware guarantees.
- Virtual-state data is still an opaque marker; validating reciprocal
  chain mappings is not full selected-chain ancestry/consensus validation.
  No real DB import, full Kaspa node storage, pruning/UTXO commitments, network,
  signing, keys or funds. Complete consensus serialization, validated full
  block/state transitions, multi-store transaction coordination, scalable
  durable engine integration, lock/ownership, explicit durable intent and
  recovery protocol, and independent real-data interoperability tests remain
  prerequisites.

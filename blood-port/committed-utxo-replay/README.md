# Committed accepted UTXO replay

A bounded offline integration of actual Blood accepted-transaction state
replay, exact Kaspa MuHash, and the validated, durable snapshot/WAL journal.
Compatible with the pinned Rusty Kaspa v2.3.0 algorithms on these test
fixtures, not a fully validating or mainnet-ready node.

## Reference and trust boundary

Pinned source in the supplied checkout:

- `consensus/src/pipeline/virtual_processor/utxo_validation.rs`:
  `calculate_utxo_state` accumulates validated coinbase and accepted
  transactions in consensus merge-set order, updates the UTXO diff and
  rolling multiset; `verify_expected_utxo_state` finalizes the multiset
  and compares it against the header's `utxo_commitment`, returning
  BadUTXOCommitment if different.
- `consensus/src/pipeline/virtual_processor/processor.rs`,
  `commit_virtual_state`: one RocksDB WriteBatch applies accumulated
  UTXO changes, updates virtual state, and changes the selected-chain
  mappings. The Blood journal models all-or-nothing consistency for a
  small analogous snapshot, not the Rust on-disk database format.
- `consensus/core/src/muhash.rs`: exact outpoint/UTXO preimage and
  transaction add/removal.
- `crypto/muhash/src/{lib,u3072}.rs`: exact MuHash3072 algorithm
  and canonical residue serialization.

Prior Blood packages are used **as-is**: `accepted-tx-state`
(actual structural transaction/parser hash, isolation, context checks,
exact populated-input match and net reversible diff), `utxo-commitment`
(exact rolling MuHash plus actual logical state), `storage-revision-replay`
(canonical logical-to-physical snapshot witness and selected-chain metadata
pair checks), and `journal-state-replay`/`storage-journal`
(exact before/after image planning, native durable append, explicit partial
tail recovery and checkpoint). Their dependency DAG is staged unchanged.

**The expected predecessor root and successor root must be independently
authenticated by the trusted caller, and every accepted transaction must
already have passed the correct consensus authorization in its original
source-block context.** This package compares roots, not headers or proof of
work. It does not prove their provenance, source block order, acceptance,
script/covenant authorization, or reward/subsidy correctness. The opaque
virtual marker and reciprocal chain mappings in the canonical snapshot
are logical lab metadata; they are not authenticated header ancestry or
full virtual-state serialization. A malicious caller who supplies a
consistent but untrusted state and matching roots has not proven consensus.

## API

- `prepare(base, expected_revision, old_witness, accepted, context,
  new_metadata, predecessor_root, successor_root)` is **pure**.
  It demands exact canonical old snapshot equality, rebuilds its full
  UTXO MuHash and matches the authenticated predecessor-root claim, calls
  actual accepted replay (including declared fee/mass and input witnesses),
  applies the real net diff to the actual rolling commitment/state, and
  rejects unless resulting MuHash matches the claimed successor.
  It then calls the prior canonical journal planner; its next logical
  witness is independently rebuilt into a whole state and MuHash and must
  match both the incrementally computed state and root. Only then is a
  private Plan constructed. No I/O occurs in this process.
- `create` likewise validates the initial canonical witness and claimed
  root before either native file is created. The private Plan carries
  exact before/after canonical images, net delta, expected roots, and
  forward accounting (`fee_total`, `mass_totals` = storage/compute/
  transient). Plan accessors expose byte copies for inspection.
- `commit` delegates to the actual prior native journal's exact-image
  append and idempotent retry. `inspect`/pure `classify` replay the
  actual journal, check the entire recovered canonical witness and rebuild
  its MuHash at the exact old or new generation. Partial tail states remain
  explicit; errors or divergence never become a clean result.
- `checkpoint` uses the prior ordered durable snapshot-and-WAL rollover.
  `discard_candidate_tail` is separate and explicit, requires caller-side
  external reconciliation, never runs automatically or on normal commit.
  A candidate-prefix match does not prove intent identity. If an apparent
  successful durable operation cannot be verified afterwards, return
  CommitUnknown rather than falsely report no write.
- `restore` rebuilds a plan from a caller-retained exact canonical
  preimage with the same accepted intent, context, metadata, root claims
  and generation; it does not manufacture trust in the retained bytes.
  `prepare_inverse` accepts only the exact forward after-image, uses the
  original net difference and actual inverse state+MuHash, checks the
  restored full state and original root, and stages a reversible journal
  update at a **fresh increasing revision**. Inverse accounting accessors
  are zero (no new forward transactions or fee receipt).

The durable snapshot stores physical rows/metadata, not a separate header
root, serialized MuHash or transaction-authorization receipt. Inspection
requires the exact retained plan, and rebuilds roots from the full witness.
The caller is responsible for durably retaining and authenticating the
original intent, roots and preimage before a durable attempt.

## Reproduce verification

```sh
mkdir -p /path/to/workspace-scratch/committed-utxo-tests
export TMPDIR=/path/to/workspace-scratch/committed-utxo-tests
python generate_fixtures.py
python run_tests.py /path/to/blood vm
# Configure the verified LLVM 19 native stage / BLOOD_CC if necessary.
python run_tests.py /path/to/blood native
```

Harness copies byte-identical existing dependency Blood sources into a
declared temporary offline workspace, preserves nested prior dependency
paths, prints SHA-256, and runs check, tests, lint without modifying earlier
packages. The fixture generator reads only the previous independent
artificial transaction fixture JSON, forms an independent Python outpoint
map with explicit remove/add checks, and uses standard-library BLAKE2b,
independent ChaCha20 rounds, and exact Python modular arithmetic to derive
the full UTXO roots. Both expected roots are independently computed from
the whole map; the tested actual Blood transition must produce them.
Fixture includes a synthetic selected-parent coinbase, one v0 spend of
a synthetic mature entry, then one v1 accepted spend of that synthetic
output in a later source-block context. No signatures, live requests,
real utxo DB or funds. Pinned public empty MuHash known answer verifies
the independent reference. Exact fixture outputs:

- Prior root: `9e15d8be78958275a9d95d0309ed7db3f211c6b4d442c49cd8cf5ccf1d40faef`
- Successor root: `da3fd32638cbb570ab18b3432595260d43fb67f71a91cac031aa0a120d828468`
- Fee 200,000 synthetic sompi; storage/compute/transient 250,000/599/1,356.

Pure tests cover correct full root/state replay, stale or wrong witness,
wrong predecessor and successor commitments, tampered accepted full hash,
exact preimage restore/new checkpoint against old WAL, and incomplete-tail
recovery staying at old root. Native tests additionally cover actual
TempDir durable create/append/checkpoint/reopen/exact-image retry/
inverse, byte-for-byte file preservation after wrong-root plans, no file
creation on wrong initial root, explicit incomplete-tail recovery, and
hard corruption refusal. The integrated simulator cut sweep verifies
complete before or after witness and matching independent root on every
cut. Exact combined forward+inverse plan test exceeds the default 64 MiB
VM allocation cap when both modular inversions run in the same test;
it is explicitly run in the native suite and does not change the VM cap.
Final: **5/5 selected pure VM, 9/9 native, check/lint clean**. The integrated native cut sweep passed **272 state/root checks across 8 cut edges**.

## Limits and next gates

- Inherits earlier strict lab caps: 256-row physical snapshot,
  128-row physical diff sides, 1 MiB image, 8 MiB WAL, 64 frames;
  accepted replay <=128 transactions, 2 MiB wire, existing codec bounds.
  Large-state and repeated-inverse VM scalability unproven.
- Local private single-writer canonical paths and caller-managed locking
  are prerequisites; no multi-process locks, path alias/race protection,
  atomic two-name bootstrap, disk authentication, real RocksDB support,
  scalable database or hardware crash guarantees. CRCs are accidental
  corruption checks, not consensus or cryptographic authentication.
- The actual consensus pipeline with authenticated predecessor headers/
  virtual state, verified source-block ordering and acceptance, complete
  scripts/covenants, actual reward/coinbase rules, pruning, peer sync,
  complete persistence metadata, and independently validated data remains
  necessary. This is not a validator replacement and does not establish
  mainnet readiness.

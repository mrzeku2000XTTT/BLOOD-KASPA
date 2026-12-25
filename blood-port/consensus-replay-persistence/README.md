# Bounded consensus replay persistence

This offline Blood module combines the actual **consensus-chain-replay**
verified accepted-past subrange with the prior **journal-state-replay**
logical/physical snapshot and durable WAL. A complete bounded multi-step
chain replay either produces one private commit plan with all net UTXO and
local checkpoint changes, or produces no plan. No individual accepted-past
checkpoint becomes durable in the middle of a single plan.

The authoritative Rusty Kaspa v2.3.0 reference remains commit
`2607c4629fe3eddad4e957247c6955358fc96e04`:
`consensus/src/pipeline/virtual_processor/processor.rs:918` commits
accumulated UTXO diff, virtual state and selected-chain changes in one
RocksDB WriteBatch; `utxo_validation.rs:188` also verifies the actual
header UTXO commitment, KIP-21 SMT sequence commitment, coinbase and
pruning/selected-parent rules. This Blood module is an exact bounded
**local logical storage** composition, not a RocksDB file implementation.
Its local checkpoint indexes model the externally accepted replay
subranges, not genuine selected-chain indexes, and the marker containing a
replay receipt is not the upstream virtual-state serialization.

## Workflow

- `initial_witness` / `create`: require external authority and a
  reference checkpoint ID / independently authenticated MuHash root.
  Materialize the full canonical UTXO witness and local index zero; verify
  the complete actual MuHash before any durable creation. Existing
  journal bootstrap rules (no atomic two-name initial creation) apply.
- `prepare`: demands authenticated predecessor/path/source-order and
  every existing replay driver authority gate; rechecks exact previous
  canonical image, local marker and independent predecessor root. Calls
  actual chain replay, which verifies genuine signature witnesses and
  original source-context rules within its supported subset, cross-links
  checkpoints, and computes the full net state and root. Derives the new
  local checkpoint list and marker **only from the returned private chain
  receipt**, stages one exact previous-to-next journal frame with actual
  net diff, verifies independently rebuilt complete next state and full
  MuHash, then returns a private Plan. No journal or snapshot changes
  happen on failure. A chain of two steps contributes both checkpoint
  mappings but advances the persistent revision by exactly one.
- `commit`: actual prior journal exact-image mutation and idempotent
  retry, followed by independent witness-root-and-marker revalidation.
  A durable operation whose after-image cannot be verified is
  CommitUnknown, not a false no-write assertion.
- `inspect` / pure `classify`: validate complete recovered before/after
  image and independently reconstruct the corresponding root and marker.
  Ambiguous/incomplete tails remain explicit; normal commit and checkpoint
  will not discard them. Tail discard intentionally not provided by this
  package; caller must reconcile and use prior journal procedure.
- `reopen`: actual clean snapshot/WAL recovery, using a caller-retained
  exact full logical witness, expected persistent revision and independently
  authenticated checkpoint/root. It validates contiguous reciprocal local
  index mappings, exact marker structure, linked receipt suffix and digest,
  canonical complete logical-to-physical witness, and recomputed MuHash.
  Clean reopen indicates observed persisted state, not retrospective proof
  a specific earlier external transaction or request succeeded.
- `restore`: regenerate the plan from retained exact preimage + actual
  original replay intent and all required authority. It re-runs validation
  (including signatures), rather than treating a local marker hash as
  permission to write.
- `prepare_inverse`: require exact forward after-image and retained private
  plan. Apply inverse of the exact prior net diff and restore the previous
  checkpoint list and marker (including prior replay receipt if any).
  Rebuild full original UTXO root and original logical state at a fresh,
  increasing persistent revision. Never rolls back durable revision or
  interprets inverse as new accepted forward transactions.
- `checkpoint`: prior ordered stable snapshot/WAL rollover retested after
  actual linked replay. Old completed journal is not used as authority for
  the origin of the retained state.

Uses byte-identical source of the prior chain, driver, orchestrator,
contextual validation, UTXO-state/MuHash, storage codec, persistence,
storage-revision replay, storage-journal and journal-state adapter
packages. The committed-utxo-replay package's former accepted-witness
planner is not re-run with synthesized transaction contexts: this module
uses its underlying exact journal primitives after the stronger actual
chain-driver validation.

## Local marker format, not consensus data

`BRCPERSIST01` (12 bytes), checkpoint (32), MuHash root (32), receipt
length (LE64), digest (32), exact latest `BRCCHAIN01` receipt bytes.
An initial marker at local index 0 is exactly 116 bytes with length 0 and
zero digest. Nonempty marker digest is the existing keyed-by-public-domain
BLAKE2b-256 `BloodChainReplayV1` of exact latest raw receipt. The local
marker checks the receipt's initial and final checkpoint path suffix,
roots' internal continuity, ordered compact source roster, bounds,
nondecreasing local POV DAA, totals and exact consumed bytes; the final
root is also rebuilt independently from full UTXO state. It retains only
the latest complete replay batch receipt in the marker (previous marker
may be recoverable from retained intent/plan, previous canonical snapshot,
or journal history until checkpoint rollover), not a complete receipt
archive. No claim that the public-domain hash authenticates data against a
malicious writer, that old roots supplied by an attacker are authoritative,
or that receipt bytes are a full consensus proof.

## Bounds, authority and limitations

Inherits the previous bounded replay: maximum 8 checkpoint steps, 32 total
transactions/source groups, 2 MiB wire, 8 MiB aggregate driver receipts;
marker receipt <=8 KiB; local index <=126 and physical snapshot <=256
rows / 1 MiB, physical diff sides <=128 rows, WAL <=8 MiB /64 frames,
all enforced by actual prior packages. Dynamic physical capacity may be
smaller than local index ceiling. The test harness uses the caller's
private single-writer canonical paths and prior signed offline compiler/
native toolchain; existing filesystem/WAL requirements, no multi-process
locking, path race protection, automatic interrupted bootstrap repair, real
RocksDB or production crash guarantees. Caller must durably retain its
complete logical witness, exact old image and original replay intent
outside this module to independently recover or invert after restart.
Storage does not authenticate external headers, selected chain, source
block acceptance, UTXO provenance, coinbase correctness, accepted-past
coverage, or current KIP21 SMT sequence commitment; actual prior signed
replay supports only its standard single-input v0 subset. A caller cannot
turn matching attacker-supplied claims into a fully admitted block.
No live peer/network, key handling, signing, funds or mainnet.

## Verification

`python generate.py --check` first re-runs the pinned previous source
fixture generator in check mode and independently checks the exact receipt
bytes/domain digests and the marker encodings. The previous fixture uses
two unchanged published historical Schnorr witnesses from row 207 tx1 and
row 210 tx3 of the pinned Go-reference DAG corpus (see
`../consensus-chain-replay/fixture-manifest.json`); second spends the first
output. Storage mass is supplemented independently for fictional later
transaction contexts; source IDs, checkpoint IDs, source acceptance and
contexts are synthetic external claims. Neither real historical source
block nor current testnet acceptance is implied.

```sh
export TMPDIR=/path/to/disk-backed/workspace-scratch
mkdir -p "$TMPDIR"
python generate.py --check
# Put pinned official Blood 0.0.22 + staged Clang 19 on PATH;
# set BLOOD_CC and LD_LIBRARY_PATH as needed.
./test.sh
```

See VERIFICATION.md for measured results and the explicit unchanged VM
allocation-cap limits.

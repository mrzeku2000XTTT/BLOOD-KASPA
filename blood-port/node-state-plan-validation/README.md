# General bounded offline node-state plan validation

This is a Blood-native general typed **review and approval API** around
the actual `node-state-replay-service` and its underlying validated
durable `consensus-replay-persistence` plan. It is not hardcoded to the
CLI fixture, has no embedded checkpoint IDs/roots, and accepts any
canonical bounded portable intent supported by the existing transaction
context/chain replay implementation. The fixture-only native
`node-state-cli` and all prior code/tests remain unchanged.

**External authority is still mandatory.** This module never derives
trusted actual DAG ancestry, source acceptance/ordering, UTXO provenance,
coinbase accounting or complete consensus from the supplied intent or
matching hashes. All evidence remains `OfflineClaimOnly`; a review is
prospective and not durable until an explicitly approved actual commit
and verified reopen. No live network, keys, wallet, signing, funds,
admitted-block flag or full node support.

Pinned reference: Rusty Kaspa 2.3.0
`2607c4629fe3eddad4e957247c6955358fc96e04`. Actual Rust
`commit_virtual_state` atomically updates UTXO diff, virtual state and
selected-chain mappings; `verify_expected_utxo_state` additionally
checks the authenticated header UTXO root, KIP-21 SMT sequence commitment,
coinbase, pruning and selected-parent rules. This remains bounded local
storage composition, not Rust RocksDB or full contextual acceptance.

## Independent external inputs

- `Anchor` is the independently authenticated expected predecessor
  **claim** (revision, checkpoint, MuHash root, latest local receipt
  digest) and independently expected exact local physical image digest
  (`BloodReplaySnapshotV1` public domain).
- `Target` is independently authenticated expected successor physical
  revision, checkpoint and MuHash root. For forward replay physical
  revision increments once for the complete bounded batch. Root and
  checkpoint are checked against intent AND actual validated plan.
- `Policy` requires explicit offline-only scope, independent predecessor
  and successor authentication, expected canonical intent digest and
  prior service authorization (including per-step external source
  context, accepted refs/order, remaining source rules, UTXO completeness
  and coinbase authority). The independent digest and before/after
  claims are separate from raw intent bytes; do not fabricate external
  trust from coherent attacker-supplied claims.
- `Approval` is separate explicitly authorized execution of one
  reviewed direction (forward/inverse) and exact local review digest.
  This is an out-of-band caller decision, not a cryptographic signature
  or bearer authentication credential; caller must establish external
  authority/approval honestly on each restart/retry.

## General workflow

1. `preview_initial` purely rebuilds a complete canonical initial image
   from arbitrary bounded records plus independent initial root and
   exact expected image digest. Require offline root authority; no
   filesystem mutations. `initialize` additionally requires explicit
   initial image approval, calls actual service to create durable state,
   and checks resulting observed state exactly matches preview.
2. Retain canonical original `BRSREQ001` portable intent bytes (previous
   service format; exact before image, source order, original transaction
   wires and actual context inputs, **no** stored authority flags).
3. `review` validates independent external policy, compares exact
   before-claim/root/image and final claimed checkpoint/root, then calls
   actual `service.prepare_intent`, which re-validates source authority,
   genuine transaction/context signatures, chain link and MuHash, and
   returns private checked exact-image journal plan. Rebuild and
   independently verify both before and planned after physical snapshots
   using the actual service. Capture actual physical WAL frame digest.
   Returns private `Review` with complete before and **prospective**
   after canonical status, bound original intent digest and review digest.
   No I/O or mutable state is accepted in review.
4. Inspect `review_bytes`, `before_status`, `planned_status`,
   `digest`, `journal_frame_digest`, `bound_intent`, `direction`,
   `scope_of`. All statuses use prior canonical `BRSERVICE01`
   OfflineClaimOnly format. Planned after-image does not imply persistence.
5. `commit` requires explicit approved review direction and exact digest,
   recalculates its canonical review/frame hash, then actual
   `persistence.commit` compares exact on-disk before or after image,
   writes only the actual validated WAL plan, handles exact-image
   idempotence, and reopens actual durable files through service. Returns
   actual observed status only when it exactly matches all reviewed
   after-status bytes; uncertainty is a refusal/CommitUnknown rather than
   false success. Wrong digest/direction/approval fail before mutation.
   `execute` performs the same sequence from retained raw bytes and
   independently supplied policy/approval on a new call after restart.
6. `reopen` independently verifies clean stored state through the actual
   service and also compares the expected exact local image digest, so
   matching root/checkpoint/latest-receipt alone does not substitute for
   the independently expected local image. A fresh expected Anchor may
   be retained from the actual reviewed state for local identity;
   `status_anchor` itself cannot establish external predecessor trust.
7. `review_inverse` accepts only a private actual forward review, exact
   original semantic restoration root/checkpoint with fresh increasing
   revision, and separate externally authenticated restoration target.
   Construct inverse of actual original validated net diff, never
   caller-supplied replacement state. Review inverse exact frame/image/
   status and require a **different inverse** approval digest/direction.
   `execute_inverse` reconstructs original forward review from original
   portable intent + external claims on a new invocation before actual
   inverse. Exact inverse retry is idempotent; stale/divergent future
   generations refuse. No automatic tail repair/deletion.

## Local canonical review format

`BRPLAN01` (8 bytes), scope byte 1 (OfflineClaimOnly), direction byte
0 forward / 1 inverse, original portable intent digest (32), exact physical
planned WAL frame digest (32), before-status length LE64 and bytes,
planned-after-status length LE64 and bytes. The actual planned WAL frame
is independently exact journal bytes, including after-image, batch,
position and CRC. Domains: BLAKE2b-256 with public keys
`BloodReplayPlanFrameV1` and `BloodReplayPlanReviewV1`.
This binds an external decision to exact local reviewed transition,
not a network signature, proof of external authorization, or future
consensus admission. Caller must retain original intent/independent
policy/approved review digest. Review is an immutable private typed
plan; raw review bytes alone do not authorize execution.

## Scope and limits

Inherits previous actual verifier limits: maximum portable 4 MiB,
1 MiB before-image, 8 bounded checkpoint steps, 32 aggregate tx/source
groups, 2 MiB transaction wire, 256 physical rows /1 MiB, 128 rows per
physical diff side, 64 frames /8 MiB WAL, local checkpoint index <=126,
latest receipt <=8 KiB. Actual dynamic capacity can be smaller. Existing
standard single-input v0 source-context signature/transaction validation
subset only; multiinput, all script/covenant/coinbase/accepted-past/DAA
rules are not proven by external authority, and full current KIP-21
sequence commitment admission remains separate. Caller uses private
single-writer canonical paths, prior journal's exact stable-write
contract and externally retained independent data. No live peer or
external auth provider, multi-process locks, path alias/race protections,
true RocksDB, bootstrap across two filenames atomically, unbounded
consensus state or production crash guarantees.

## Reproduce

```sh
export TMPDIR=/path/to/disk-backed/workspace-scratch
mkdir -p "$TMPDIR"
python generate.py --check
# Verified Blood 0.0.22, private staged LLVM 19, offline.
./test.sh
```

Independent Python fixture generator re-runs previous historical public
Go corpus witness generators and builds exact portable intents, physical
image bytes, physical WAL frame nibble/CRC encodings, canonical statuses
and complete direction-bound review bytes from independent original
signature/mass/root/receipt references, never from Blood output. The same
linked published signatures are tested as two separate independently
approved bounded proposals and alternatively as one combined proposal.
Actual native state, review digests and exact independently expected
statuses are verified through durable initialize/review/approval/commit/
reopen/retry/inverse. Current synthetic later source contexts preserve
original historical signatures; no claim of current or historical actual
block admission. See VERIFICATION.md.

# Bounded offline node replay coordinator

One future-node coordinator around existing actual Blood validators,
context/accepted-past replay and general durable plan approval. No new
consensus shortcuts, arbitrary persisted admission status, keys, signing,
wallet, funds, live P2P, mining or RPC. Pinned Rusty Kaspa v2.3.0
`2607c4629fe3eddad4e957247c6955358fc96e04`. All results remain
**OfflineClaimOnly**.

**Two evidence paths are deliberately distinct.** The current public
TN10 archive proves real same-header/body isolation/declared-target PoW
but lacks authenticated full predecessor DAG/window context. The older
public Go signed-witness pair is exercised in independently supplied
synthetic later transaction contexts with supplemented mass; its exact
current synthetic replay bytes are not claimed to belong to those
modern source headers. Do not join unrelated evidence to imply a real
block was admitted.

## Strict block-bound path (`BlockBoundSubset`)

`review_bound(raw_intent, evidence, plan_policy, bound_authority)`
requires explicit offline mode and external prior UTXO state,
known-status and complete anchored context authority, accepted source
membership/order, complete checkpoint transition, and remaining
rules/coinbase-accounting authority. The previous independently
authenticated general plan policy, intent digest, source-level
transaction authority, exact predecessor image and expected successor
root remain mandatory.

The coordinator calls actual source implementations, not caller booleans
named "header passed":

1. Decode the exact independently digest-bound portable intent through
   existing replay-service canonical codec. Require a unique,
   complete roster containing only all referenced source and checkpoint
   blocks. Evidence includes actual canonical header hash preimage,
   claimed block ID, exact ordered canonical transaction preimages,
   bounded previous actual headers, known status records, complete
   authenticated common anchor/cache and processing pruning point.
2. `observe` constructs an independent actual queue and submits the
   immutable header/body to existing header/body/pipeline validators.
   Known status records are supplied only with explicit context
   authority; untrusted status records and incomplete context do not
   become assumed known. Actual declared-target PoW and body binding
   happen through existing pipeline. `observe` exposes the actual
   diagnostic and queue phase without causing durable writes.
3. For **every** needed source and checkpoint, require the real
   queue `AwaitingFurtherValidation` phase, actual header
   `PartialPass` (PoW and bounded contextual GHOSTDAG/DAA/work/PMT
   checks) and actual body `Accepted`. Header-only success or
   missing/known-status-only/unsupported historical context is
   insufficient. Extract the actual verified identity, PoW level,
   body Merkle root, header UTXO root, selected parent, DAA/PMT,
   blue score/work and transaction count into a private receipt.
4. For each requested checkpoint, require actual derived selected parent
   equals its predecessor in this **direct checkpoint-step subset**;
   actual checkpoint DAA equals accepted-past POV DAA; expected after
   MuHash equals the **checkpoint header's UTXO commitment**, not
   candidate own-body root. For each source, derive DAA and PMT from
   that actual source's header/context report, require equality with
   requested source context, and traverse actual local parent graph to
   establish source lies in checkpoint's past. This bounded traversal
   never guesses ancestry beyond externally authenticated anchor.
5. Independently decode each selected accepted transaction's supplied
   wire using actual protobuf transaction decoder. Require exact source
   ID, original nonzero body ordinal (coinbase slot not accepted by this
   subrange API), exact canonical transaction bytes at that body slot,
   ID and full hash match the actual source body's committed bytes.
   `check_body_slot` is a standalone diagnostic of this body binding;
   it does NOT prove source acceptance/PMT/PoW. Complete accepted source
   membership/order and coverage are still externally attested; local
   ancestor membership is necessary, not sufficient for actual accepted
   mergeset/accepted-ID sequencing commitment.
6. Only after all these gates can actual `node-state-plan-validation`
   prepare a prospective private reviewed chain replay; actual driver
   validates contextual standard transaction signature/input state/mass,
   independently reconstructs roots and reversible net diff, and
   constructs an exact WAL plan. No full header/UTXO admission flag.
   Source body coinbase/reward and remaining consensus rules beyond
   implemented checks remain independent authority requirements; full
   KIP-21 SMT sequencing commitment and actual accepted-past exhaustive
   state are not proved.

**Measured strict path is fail-closed, not a positive network acceptance
claim.** Actual source public block #0 and checkpoint #2 have a real
direct-parent relationship in the retained archive, but complete
historical header context/accepted-past accumulator and authenticated
UTXO state are absent. Even supplied known-body statuses leave actual
queue phase WaitingTrustedContext. The strict coordinator returns no
private durable plan; native test verifies both files remain exactly
unchanged. No mined or fabricated positive header is used. Future complete
authentic scope can use this strict API without replacing the validators.

## Explicit accepted-history-only path
(`ExternalAcceptedHistoryOnly`)

`review_history(raw, policy, history_authority)` is a separate offline
entry for an externally authenticated accepted standard subrange whose
actual full source header/body/ancestry validation occurred externally.
It has no evidence argument, cannot reuse/infer authority from unrelated
header/body diagnostics, and explicitly requires prior state, external
accepted history, complete source context, complete checkpoint
transition, and remaining rules/coinbase authority. Previous general
policy and per-step source gates still apply. Actual contextual signature
verification, root chain and durable private plan all run in existing
code. It has an **empty checked-block receipt list** and distinct mode.
The known Go public original linked signatures validate with the prior
synthetic offline fixture authority only. No upgrade to strict block
bound or full admission.

## Review, persistence and approval

Both paths share actual prior general plan API and exact durable commit:
- Pure prospective `review_bytes`/digest, scope/mode/direction,
  checked-block receipts, before and planned statuses allow inspection.
  No state mutation from diagnostics or review.
- `commit` requires independent explicit offline approval bound to
  **exact coordinator review digest AND mode AND direction**. The actual
  prior plan's private exact-image commit additionally proves matching
  prior/after state and clean reopen. Mode-switch approval refuses without
  state change. `execute_bound` or `execute_history` regenerates the
  real review from externally retained intent/evidence/authority on
  new call. Successful outcome reports mode and OfflineClaimOnly.
- `review_inverse` delegates to actual prior reversible plan and
  independent restoration root/checkpoint/new-revision expectation;
  preserves original mode/reviewed source evidence, and requires distinct
  inverse coordinator review digest/approval. Exact idempotence and
  uncertain tail handling inherited. Local prior plan service exposes
  external-anchor checked init/reopen, no new alternate filesystem layer.

Local review format: `BRNODE01` (8 bytes), scope byte1,
mode byte0 strict/1 external history, direction byte0 forward/1 inverse,
original intent digest32, prior exact general review digest32,
block-receipt count LE64, then each strict checked block's ID32,
body root32, header UTXO root32, selected parent32, DAA/PMT/blue score
LE64, blue work BE24, actual proof level byte, tx count LE64.
Public-domain keyed BLAKE2b-256 `BloodNodeCoordinatorV1` binds these
canonical local review bytes. This is NOT a network signature or external
authentication credential. Strict authority never inferred from local
digest; retained exact evidence and independently verified authority
needed to reconstruct it after restart.

## Bounds and gaps

Maximum 40 evidence blocks (32 source groups +8 checkpoints), 16 MiB
aggregate canonical header/body and supplied local predecessor preimages,
up to 128 tx/body (1 MiB total, 64 KiB each), 126 prior headers/block,
256 known status records, 661 DAA /27 PMT cache records; true effective
capacity depends on earlier packages. Local ancestor queue at most 2048
entries. Previous general intent, context, signed standard single-input
v0 replay, physical snapshot/WAL bounds all remain active. External
claim/authorization provider is not implemented. No production full
header/contextual-body/source/accepted SMT/pruning/UTXO consensus or
actual live node status. Prior canonical private single-writer filesystem
assumptions and retained intent/evidence contract in force.

## Verify

```sh
export TMPDIR=/path/to/disk-backed/workspace-scratch
mkdir -p "$TMPDIR"
python generate.py --check
# Official pinned Blood 0.0.22 and staged Clang 19 native toolchain.
./test.sh
```

Independent Python checks retained actual modern TN10 same-block
header/body/PoW vectors, actual selected source transaction full hash,
ID and protobuf bytes independently, and separately the historical
original-linked signature replay, full MuHash and plan review digest
vectors. No external retrieval, nonce change/search, state signing or
user files. See VERIFICATION.md.

# Durable current TN10 initial-sync partial progress

Blood 0.0.22 package `kaspa_tn10_sync_progress_store`, namespace
`kaspa.tn10_sync_progress`. This persists actual **offline partial
predecessor acquisition + node evidence-coordinator progress**, not
the whole IBD protocol, current accepted status, or a UTXO state.
Pinned Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`. Exact public block
header/body and independently reconstructed routed envelope fixtures
already verified by prior `tn10-window-acquisition`,
`tn10-frontier-relay-intake` and `tn10-node-evidence-coordinator`.
No actual external network calls, new signatures, keys, funds, or
publication.

## Source-bound replay, not another candidate-store wrapper

The previously implemented node candidate catalog persists immutable
candidate/header/body/routed evidence. This separate layer now
persists **the exact event history and phase of both opaque session
state machines**, including pending staged route replies which the
existing acquisition-only save intentionally refuses to discard or
serialize as committed.

A private `Source` requires genuine prior `VerifiedBundle`, exact
canonical source rows and an independently expected source pin;
stored bytes include original ordered header preimages, pin and
replay clock. Fresh replay must supply those independently verified
source objects; disk bytes and hashes alone cannot create authority.
Private `Progress` evolves both existing opaque engines together:

- `start`: all provided source rows visible, stable target hash,
  exact batch and first route. Bind independent partial-window
  checkpoint and coordinator to same source pin.
- `offer`: actual original body isolation through coordinator;
  reject unsuccessful body rather than hiding it in durable progress.
- `receive`: exact original routed response bytes accepted by both
  session state machines; compare route ID, block ID, canonical
  header and wire digest; preserve staged replies without claiming
  revealed history. Acquisition checkpoint stays unchanged until
  independently pinned expansion.
- `expand`: exact opaque verified new source, new independently
  expected pin, unused route. Rebind both sessions, verify new
  revealed set and new checkpoint; coordinator migrates isolated
  bodies by stable block ID.
- `retire`: explicit restart of dry-run routes at a committed
  acquisition boundary only. Existing `save/resume` uses a greater
  route ID, rebuilds coordinator and re-offers exact retained
  isolated original bodies. Refuse pending staged or incomplete
  non-isolated bodies rather than silently discard them. Old
  historical response routes on restarted state are rejected.
  No old live socket exists; persistent routes are offline replay
  evidence, never authority to send/reuse network requests.

After every successful operation, validate **both exact outstanding
route vectors**, source pin, target, visible counts, staged count,
partial checkpoint wire and pin, zero current writable candidates,
zero authentic history/window/cache/current UTXO flags. Gather actual
opaque candidate evidence from the real coordinator and retain only
unique exact candidate object digests. Store canonical source
proof/action transcript required to replay all state (including
canonical bodies and wires) but reuse existing candidate catalog for
the indexed durable candidate objects. This is not a second UTXO or
candidate database, and the transcript is bounded rather than a
production append-only archive. Max source rows32, events64, tape8MiB,
candidate records64; existing coordinator limits remain in effect.

## Durable generation and two-pointer recovery protocol

A `KBSYNC01` immutable generation binds local revision, previous
immutable generation digest, exact existing candidate catalog digest
and committed evidence count, full event tape (`KBSYNCT1`), exact phase
witness (`KBSYEV01`: target/source/checkpoint pin, canonical partial
checkpoint bytes, local high-water and every route ID/expected hash/
awaiting-or-staged flag, sample deficits, local body/input counts),
and SHA-256. On recovery, actual operations are replayed through
both sealed APIs against external independent verified sources and
the resulting full exact phase bytes must match. Previous immutable
generation and strict prior event prefix are checked. No stored
authority booleans can advance current acceptance.

The two stores intentionally have separate physical pointers. Since
the candidate store is monotone evidence-only, the safe cross-store
commit order is:

1. Stable-write/readback immutable next sync generation.
2. Stable-write durable `KBSYINT1` intent binding exact old/new sync
   generation digest and old/new candidate catalog digest.
3. Activate actual existing candidate catalog (if new evidence). A
   route-only update reuses its unchanged digest with no catalog
   update. Candidate objects and catalog have their own verified
   stable activation protocol.
4. Bind exact independently reconstructed candidate list and digest
   to the target generation, then atomically stable-write the small
   `KBSYACT1` sync active pointer last.

All reads bounded regular-file no-follow; stable writes use actual
Blood `write_durable(..., Stable)` and exact readback. Prior immutable
generations retained. Read-only `reopen` **refuses** if candidate
catalog is ahead, not claiming false old/new phase alignment.
`recover_pending` replays the exact immutable intent and both old/new
verified generations; if candidate pointer still old, reconstruct
and activate its actual candidate plan; if already new, require
exact fresh source-rebound candidate catalog and finish the progress
pointer. Divergent catalogue/intent/source, corruption and stale
pointers fail closed. Exact retry is idempotent. This is explicit
reconciliation, not a claim of physically simultaneous two-file
replacement. Candidate store contains no currently admitted state;
there is no active current UTXO writer.

Public API `source/start/offer/receive/expand/retire/inspect`,
`initial/prepare/initialize/commit/reopen/recover_pending`,
`progress`, `generation_digest`, `generation_revision`,
`catalog_digest`, `catalog_view`, `coordinator`, `current_inputs`,
`current_bundle` and `current_candidates`. Current pipeline query
still returns only the existing independent WriteBlocked gates. The
prototype does not protect against an attacker deleting all files or
rolling both pointers back to an earlier formerly valid generation;
an independently recorded latest digest can detect such rollback.
No arbitrary concurrent writers, hostile ancestor filesystem, or
power-loss guarantee.

## Actual original evidence and independent exact generation oracle

Tested source sets are original public capture [8], [7,8], [6,7,8],
replay clock 1798150300000, actual target row8 stable hash
`7c5de0d41b43cad54969d76a1cca09430ea838dfb6a02251f570d5451cf7e577`.

| Local generation | Action | Current route high-water | Candidate evidence records |
| --- | --- | ---: | ---: |
| 0 | Original row8 source + header proof | 400 | 1 |
| 1 | Original row8 canonical isolated body | 400 | 2 |
| 2 | Original routed row7 reply, **still staged** | 400 | 3 |
| 3 | Verified expanded pool [7,8], one conditional link | 401 | 5 |
| 4 | Retire old route401; new route402; unchanged candidate catalog | 402 | 5 |
| 5 | Original row6 reply on fresh route402, **staged** | 402 | 6 |
| 6 | Verified [6,7,8], two conditional links; outstanding rows4/5 | 404 | 9 |

The actual row6 canonical header/body unchanged; routed envelope
route402 is independently reconstructed for offline route restart.
Old route401 is rejected. At generation6 routes403 and404 are
awaiting exact original missing-direct IDs, target's local ordinal2,
conditional anchor row6, exact original checkpoint SHA
`c3290fbc4a7d6dbd0d6b8f953ff02ebd2222de4919d2ce31fe240d22cafdb037`.
There are still zero sampled DAA/PMT records; deficits remain
661, 150 minimum DAA and 27 PMT. This is genuine partial ancestry
progress, **not** authenticated current predecessor status.

`generate.py` uses the independently verified canonical original
public source vectors, parses exact prior acquisition binary
checkpoint fixtures and route bytes, independently computes
event-tape, phase, candidate-catalog and sync generation bytes.
All seven expected identities in `oracle.json` / `oracle.blood`
are native matched. Final progress generation
`b501abc5214d4cc708f9c25d100df55952f19e2151dabd8060993db24c55577f`,
actual candidate catalog
`8a1c179a243b2a5e611c771b05985a54a61aad0d0da726a44c472e13b81f1491`.

Native test checkpoints each actual generation, exercises intent
before candidate activation and candidate-ahead recovery, both
strict source recovery and route retirement, exact pending history,
reopen after each generation, missing source refusal, corrupt
immutable progress refusal, genuine final independent WriteBlocked
gate. VM tests initial exact combined checkpoint/route state and
corrupt tape/intent shape. `test.sh vm` / `native` use source-only
prior packages and actual fixture fragments; `test.sh crash` adds
controlled real process termination at cross-catalogue publication
boundary (see verification). Dedicated workspace TMPDIR. No prior
module edits.

Remaining engineering requirements include independently authenticated
current selected-parent/predecessor status, adopted pruning state,
complete sampled DAA/PMT windows and clock, complete root-authenticated
accepted-past UTXO/merge sources, contextual transaction/finality and
reward checks, authenticated sequence lanes and recomputed body-state
commitments. Neither partial checkpoint nor persisted candidate
evidence can substitute these requirements.

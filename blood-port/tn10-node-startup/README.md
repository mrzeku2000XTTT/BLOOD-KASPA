# TN10 local node startup, clean shutdown and recovery readiness

Blood 0.0.22, namespace `kaspa.tn10_node_startup`, package
`kaspa_tn10_node_startup`. This is a **local offline startup/readiness
service** for the pinned Rusty Kaspa v2.3.0 port, not a live or synced
node. It joins actual existing verified genesis checkpoint, local
genesis-only known status, and source-replayed persistent candidate
sync. It introduces no new UTXO, sync or candidate journal.

## Locally verified genesis

`configured(capture, independently_expected_capture_pin,
independently_expected_genesis_proof_pin)` reuses the actual prior
`tn10-local-predecessor-authority.open_local` and
`attest_genesis_pruning`. The original capture consists of four actual
previous isolated official Rusty Kaspa v2.3.0 reference protocol
responses (combined native P2P/RPC test, routes23 and24); independently
replayed configured TN10 genesis, empty UTXO and 251-level canonical
genesis proof self-comparison. The only known local status is the
configured genesis body. It does **not** authenticate any current
captured predecessor or adopted pruning point.

Actual genesis hash:
`f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370`
and verified empty UTXO root:
`544eb3142c000f0ad2c76ac41f4222abbababed830eeafee4b6dc56b52d5cac0`.
Capture pin
`fff472c784e7e1c809d1d44651ab376f9133f9d394d5d547b3def31663fec8e4`;
actual genesis proof comparison pin
`f9d5a8fc97ba41b4f6c7b9bcc6e8bb179c89a5910f95e686ac59edafab12402e`.
The pristine existing checkpoint image SHA256
`365653d56d5e09e1c6596b531a46806d95abfe6006a945dae7923d978e7e5907`
is independently reconstructed in `generate.py` from the source
capture and the exact existing BLAKE3-checksummed checkpoint codec.

Use the existing `kaspa.checkpoint.create` to persist the actual
pristine genesis evidence, then `kaspa.checkpoint.reopen` and compare
its exact digest, configured trusted genesis and empty evidence
generation. Any previously extended, malformed, mismatched or corrupt
local genesis image refuses startup. The service does not silently
overwrite a current genesis checkpoint or create a different network.

## Lifecycle, clean/unclean restart and current evidence query

The only new mutable file is a small 388-byte SHA256-bound
`KBNODE01` lifecycle seal:
format version, open/clean state, increasing startup epoch,
exact genesis ID/root/capture/image/proof pins, and optional current
sync generation/revision/catalog digest/source/partial checkpoint/
target/high-water/phase/route and evidence counts. No current
admission or live-ready fields can be set in the format.

`paths_for_prefix` derives disjoint genesis, sync, candidate and
lifecycle names; explicit Paths can refer to an already existing
private sync prefix. Check basic path collisions; trusted private
directory and one process/writer contract remain required.

- `initialize`: explicit first installation, verify/create exact
  pristine genesis, read current persistent progress if present
  (or genesis-only if both sync/candidate/intent absent), and mark
  lifecycle open epoch1 using actual Blood stable atomic replacement
  and exact readback. No overwritten existing marker.
- `startup`: read existing seal, independently reverify real
  genesis and source-replayed progress. If prior clean, current
  digest and full recorded progress reference must match that exact
  clean shutdown. If prior open, verify exact progress is unchanged
  or a bounded immutable descendant of recorded generation, then
  mark new open epoch. Old mutable handle cannot shut down a newer
  epoch.
- Candidate-ahead interrupted sync is explicitly detected. On unclean
  startup, first preflight exact previous sync pointer ancestry, then
  delegate to prior `tn10_sync_progress.recover_pending` for independent
  source replay, durable intent reconciliation and candidate/progress
  rebind. No duplicated copy of this journal. Clean startup / read-only
  query / shutdown refuse incomplete recovery instead of fabricating
  a clean marker.
- `shutdown`: require exact still-running epoch marker, genuine current
  genesis and source-replayed progress (possibly advanced since start,
  provided exact immutable ancestry). Stable-write one **clean** marker
  capturing that current coherent phase. A staged routed reply can be
  durably recorded, not discarded; historical route IDs remain
  offline replay records, not reusable live connections.
- `read_only`: no writes or recovery, verify existing marker/genesis/
  current coherent source-replayed progress. If marker open and actual
  validated progress advanced, view reports the actual latest partial
  state; marker digest still refers to last lifecycle seal.

`readiness` is typed `GenesisOnly`, `PartialWaitingRoutes` or
`PartialStagedReplies`, separate origin `Fresh`, `CleanRestart`,
`UncleanRestart`, `ReadOnly`, exact epoch and observed generation.
All `synced`, `current_admission_allowed`, `current_active_utxo`,
`public_network_started` remain false. Local genesis-only
`local_checkpoint`, `local_authority` are available to existing
network service adapters; no listener or peer starts here.

`query(view)` exposes the actual opaque prior
`kaspa.tn10_sync_progress.Recovered` for the existing blocks CLI
`kaspa.tn10_node_query.bind_recovered`, not a duplicated query or
synthetic checkpoint. `candidate(view,id)` joins real coordinator
row report / exact durable catalogue gate to the existing read-only
local-authority ancestor index, derived from the exact recovered
source bundle. It reports observed graph shape only; all non-genesis
current statuses remain missing and the real WriteBlocked gate
retains DurableCurrentTn10Authority. Current source remains bounded by
earlier 32-row progress store; not claims of full current persistent
on-disk index or full IBD.

## Verification

Independent `oracle.json` / `oracle.blood` derive 8 exact lifecycle
marker digests from the verified previous original source capture
and prior independent seven-generation sync oracle. Independent
Python single-chunk BLAKE3 is checked against known empty digest,
then reconstructs actual existing pristine checkpoint image exactly.

VM tests use actual captured reference responses, real genesis proof,
independent expected image pin and marker shape plus forged capture
refusal. Native tests start genesis-only, create actual source-bound
sync through staged reply, cleanly shut down, restart exact marker,
inject the previously separately proven cross-pointer interruption
(candidate ahead, older sync pointer survives), require read-only/
shutdown refusal, then actual unclean startup reconciliation with
original verified sources. Check exact current candidacy, stale
handle refusal, corrupt genesis/lifecycle refusal without marker
write, and unexpected sync movement after clean marker refusal.
Native process-kill test runs an actual executable; see verification.

`test.sh vm` / `native` / `crash` stages immutable prior sources
and exact public fixture fragment only, verified Blood 0.0.22 and
clang19. Combined source-only manifest grants existing local
authority's checkpoint package Fs capability in its temporary
manifest because actual checkpoint disk and pure authority are used
together; production prior source bytes unchanged. Use dedicated
workspace TMPDIR.

Explicit limits: offline single-writer startup lifecycle, no process
lock, no automatic native OS service management, no full live IBD
or current ancestor/history authority, no actual current accepted
state, no public peers, keys/signatures/funds or publication.
A killed private test process at an explicit stable boundary is
not arbitrary hardware power-loss certification or protection
against attacker-controlled entire filesystem rollback.

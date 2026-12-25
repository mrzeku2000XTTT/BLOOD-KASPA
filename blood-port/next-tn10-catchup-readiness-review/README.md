# TN10 intrusive pruning catch-up readiness and proof-only staging timestamp
Official Rust v2.3.0 commit 2607c4629fe3eddad4e957247c6955358fc96e04.
Native Blood diagnostic. The leading/transitional known-chain
PruningCatchUp branch of IbdFlow does not download a new proof:
sync_headers from highest known, intrusive_pruning_point_update, then
validate_pruning_points. The earlier proof terminal/snapshot gate still
handles no-shared proof content. This new package closes the missing
**intrusive catch-up check and working-copy proposal** boundary, not a
current proof or state acceptance path.

## Exact source semantics
- Pinned Consensus::get_and_verify_path_to_new_pruning_point: get
  candidate and selected-parent GHOSTDAG data, require sampling epoch
  parent/F < candidate/F, adequate sink depth, candidate selected-chain
  ancestor of sink, valid per-header pointed claims along old-to-sink
  chain. The path queue is newest-first, trim excess back through old
  (exclusive), refuse empty old result, then trim excess front until new
  (inclusive), refuse empty new result. Store-write order is reverse
  (oldest-first); only a synthetic in-memory proposal is produced here.
- Pinned Consensus::validate_pruning_points: candidate coincides with
  separately selected header tip, then with negotiated sink, then
  entire ordered past pruning-points chain to genesis. Reuse existing
  pruningchain.path_points, valid_point and check_history with
  complete retained synthetic table. Additional conservative staged
  point equality guard refuses a working-copy point different from the
  advertised new point. No actual intrusive writes, virtual/tips/index
  rewrites, retention, stability changes or trusted body/snapshot import.
- Proof-only validate_staging_timestamps is separate, comparing current
  and staging selected tip timestamps: staging >= current and difference
  >= 600000 ms (exact equality allowed). Two exact archived header
  timestamps are reviewed as reported tip identities, not actual tip
  selection or permission to commit staging. Catchup does not require
  this proof-specific freshness heuristic.

## Genuine archive refusal adapter
Accept existing opaque prior ibdrenegotiation Decision **only** if
PruningCatchup, exact source/peer-handle/protocol/route/generation/
lifecycle, and existing headercapture Observation with ordinary mode,
matching protocol, exact highest-known to negotiated sink endpoints,
contiguous ranges and monotonic window after decision. Any captured
header must match the exact sealed historical archive canonical pin.
Antipast requires a separately bound triggering relay identity; this
narrow adapter refuses that missing context. These are structural wire
receipts, not identical live-peer transport or validated consensus.
Advertised point, selected direct parent (only if single), sink claimed
scores and exact terminal UTXO commitment derived from fixed archive,
not caller-supplied. Actual TN10 profile F432000/P1080000 verified
through compiled pinned Bps<10>. Candidate 170 score646451366,
parent169 score646451365, sink172 score646451368 fails sampling epoch
(and shallow depth). Another actual archived leading point172 with
transitional local report fails sampling as well. Refusal includes
canonical root, scopes, point, scores, exact header observation records.
Invalid/non-sample/depth/ancestry/unknown historical context cannot
promote to imported state. Even if early structural checks passed,
MissingAuthenticatedHistory remains terminal: actual validated header
DAG/pruning state and independently adopted point are unavailable.
No actual current proof, working-copy commit, snapshot request,
state import, current finality, or sync flags may become true.

## Evidence and explicit synthetic controls
Existing sealed historical archive projection and previous known-chain
decision reused without re-decoding/reconstructing a false proof. Exact
read-only accessor extension applies only to SHA-pinned previously
staged blockserving/renegotiation sources; original durable sources
remain unchanged. Adds canonical header SHA, timestamp, declared
pruning reference, and read-only archive/decision end-time getters.
Staged blockserving SHA 86c2b361837a726112df79cf5e7db3cba750e0860556447b565b2e3c7bcce0ed;
staged renegotiation SHA aa022484e11108f6c024138fdc2d690abe7b2baa09816a36198ee3d7ec58178e.
Prior original 10/10 VM IBD controls still pass.

Actual original Rust get_and_verify_path_to_new_pruning_point,
pruning_points_on_path_to_syncer_sink, are_pruning_points_in_valid_chain,
validate_pruning_points, is_pruning_sample/finality score, depth and
valid-point and proof-only staging timestamp method compiled in typed
stateless synthetic store fixture; independently compiled exact TN10
Bps profile. 21 outputs: profile, eight pre-path outcomes, four
post-working-copy outcomes, eight timestamp bounds. The micro retained
linear table P6/F2 and branch/incorrect claim/history controls are
**synthetic**, not TN10 parameters or an actual historical current
pruning chain. At old2 new6 sink20, exact new deque [6,4], chronological
write-plan [4,6], pointed proposal [0,2,4,6]; all authority false, no
state writes. Reuse existing full retained-chain oracle for expected
claims. Independent protoc exact ordinary equal-sink request/Done and
prior sealed historical header and block vectors. 53 prior canonical
and reconstructed protocol vectors (not new peer capture). Actual
archived reported proof tip timestamps row85 1798150219499 and row172
1798150229320 differ 9821ms, so exact 10-minute staging guard refuses.

## Verification
5/5 Blood VM pure synthetic, 9/9 optimized native including four
actual historical-source compositions, zero lint, three expected
external opaque receipt literal compiler denials, prior 10/10 VM under
read-only projection extension, 69 staged source pins.
vectors.py verifies exact pinned Rust Git blobs, prior archive/source
ledger and regenerates fixture with Rust1.95.0, protoc and restored
BLOOD_RESTORED_PORT_ROOT (--write generate; omit to verify).
stage.py stages exact previous renegotiation and pruning-chain sources
to fresh workspace. Blood0.0.22 offline check/lint/test catchup; VM
-k pure, native --release --timeout 180. Temporarily copy
forge-denial.blood.txt only for expected checker refusal. No external
peer, signer, mining, live proof retrieval, actual database or import.

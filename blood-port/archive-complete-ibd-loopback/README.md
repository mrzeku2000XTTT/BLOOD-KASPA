# Actual complete one-stream archival IBD wire witness

Original public Custom450 **skip-PoW** archive, point206 to candidate
high320, actual independent native Blood HTTP/2/gRPC bidirectional
`/protowire.P2P/MessageStream`. Same one native producer and consumer,
same one connection and stream, previous exact pruning bundle followed
by exact ordinary locator/header/body retrieval. This is an
**archive-only complete wire sequence**, not a genuine historical
captured peer, current ordinary pruning proof, trusted history/PMT
authority, public network or live node, complete current synchronization,
physical pruning, DB import or state application. Both roles advertise a
dedicated non-network archive-lab identity, no discovery/addresses or
transaction relay; literal 127.0.0.1 inside verified fresh network/PID
namespace. No Rust engine, wallet, funds, secrets, mining, broadcast or
public peer.

## One immutable original archive

Pinned Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04` and original compressed
integration source `testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz`
SHA256 `b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`.
Both native roles independently open the prior exact source-bound
3,056-row canonical proof/metadata archive and prior 1,200-row ordinary
header/range archive. New exact cross-check compares **all 1,200 canonical
header IDs and byte-for-byte canonical preimages** as the prefix of the
same original proof source before either preparation succeeds, not merely
same declared pruning point. Pinned:
- proof source `27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2`,
  trust plan `cd6a44347d63219116400a211b8c09119bdd65a4817c41e1e63fa53188a31928`;
- ordinary canonical source encoding
  `cdf0f3737b85df0f35bbf0cd2f99eb30cb62783fe644ee081fc8d99bb6ebf594`,
  ordinary opaque original authority pin
  `6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25`,
  ordinary metadata pin
  `4dd7162b4d8898183d624d367c3c6c7de84df232efabd6fde7ae32d96e0eb198`;
- original same p206
  `7e8da42b8fc06848695a2146822144978af24edc3cbdc18554e58d9c60afd860`,
  original root
  `1daf1e647c567efc8946989647ec121efa636710ab7bb94feba62efe844f35a1`,
  original sequence
  `50524b2ef3e631876d0e5a80d3071c58c96d43174affc86b697314f816255f31`,
  candidate high320
  `e79361110f44536008f781c21eda442af6dfef7331f6b7a646276227602bb55a`.

Frozen separately verified `archive-pruning-bundle-loopback` and
`archive-ibd-witness-loopback` pure producer and consumer libraries
are linked without editing their behavior. Original opaque descriptor,
trusted raw metadata cover, canonical original point198 UTXO typed
commitment/MuHash review plus selected-history/range authority,
every original ordered header/body hash and full tx hash Merkle proof
remain enforced. No caller truth flags, no synthetic ancestors, no
external authority from archive.

## Exact stateful phase gate and one stream

Independent frozen actual captures and independently original source
derived fixture event plans agree on all prior raw envelopes separately.
New consumer composes the previous opaque archival-read-only reviews,
then requires exact same 317+139 event transcript pin
`1b36b3e3dcb772ef16afc367994d90261180fdcdd17041b73b3102a8d72c8249`.
This is a native application transcript digest of source pins, both
previous plan pins, point/high IDs and actual direction/length/frame
hashes. It is distinct from downstream KBAWHO01 whole captured-byte
storage digest.

1. Actual events 0..256, compact proof request48 route91; receive
   255 level64 chunks and Done65, response91. Native original compact
   descriptor (471 references,175 unique canonical rows) and strict
   reconstructed original weighted geometry matching same point/root.
   Current ordinary 251-level observer still refuses this historical
   255-level profile.
2. Actual events 257..313, trusted request40 blank; original PruningPoints47,
   metadata66×3 +67 (77 full raw metadata rows), trusted block/header51×50
   (7 full and 43 header-only), Done37. Complete exact archived
   raw-metadata/transaction-root checks, explicit original missing PMT.
3. Actual events 314..316, exact point request44; original UTXO25
   chunk with 198 genuine original accepted-past rows, then34 Done.
   Native exact canonical typed root and original point commitment,
   matching previous original proof root.
4. **Only after previous complete opaque pruning-bundle review succeeds**
   does same actual client consume return first ordinary request53.
   Events 317..455 use same previous ordinary original range:
   five exact selected-chain locator request53/reply54 pairs, header
   request45 and five original header41 chunks 24/24/24/24/19,
   each requiring ACK42 including final, then Done43. Two exact
   body request58 batches 99+16, route77, 115 original body57
   responses (response77), independently canonical original header,
   transaction full hash Merkle and exact pinned body byte parity.
   Native prior ordinary session reaches verified header wire gate,
   not simulated consensus adoption. Full final review requires original
   p206 root and both complete opaque read-only reviews, 456 exact
   event pin and all 126 received ordinary responses.

Early ordinary locator before pruning bundle fails; even after exact
original pruning root review, an ordinary body request before mandatory
header ACK fails without new body evidence. Actual single-stream
producer uses previous capped response continuation adapter, no cap
increase or extra acknowledgments. All event timestamps are bounded,
per-message and cumulative byte caps preserved. No stale partial review
can produce final completed state.

The original ordinary 115 bodies have independently verified archived
full-state replay and durable-only transition modules
(`archive-ibd-proof-backed-replay`, `archive-ibd-durable-state`).
Downstream actual 456-event native consumer can independently replay
whole direction-tagged capture, retained GHOSTDAG check and verify
original full archived transaction/context state using external original
local complement; this transport intentionally does **not** perform
those consensus or storage gates, and never asserts current authority.
Do not conflate actual wire reception with solved ordinary current IBD.

## Pure composition API and reproduction

`kaspa.archive_complete_ibd.prepare(archive,trust_plan,headers,metadata)`
returns opaque Prepared after cross-source/anchor checks. `anchor` is
read-only exact shared pins; `start(p,now)` returns opaque Consumer and
first request48; `consume(mut s,raw,now)` returns optional next exact
request after prior verification; `phase` and `pruning_ready` only
report read-only status; `review` only completes after actual
pruning+ordinary read stages; `report`, `pruning_review`,
`ordinary_review`, `ordinary_frames` expose read-only prior reviews and
actual received ordinary response envelopes. Actual sent requests are
tracked in the transcript pin and independently matched by native
producer/consumer harness; downstream durable evidence must use actual
direction-tagged wire logs, not invent sent frames from expected lists.
All current/PMT/consensus-validation/state-applied flags false.

Independent `generate.py` executes prior frozen original source/protoc
oracles and compares independent prior actual event parity. Produces
only exact canonical original archive/plan/header/metadata inputs in
consumer directory; remote trusted/UTXO/115 original body input files
provided only to producer. No complete producer body/chunk payload is
loaded into consumer or compiled into either binary. Proof producer
generates original compact wire natively. Exact previous runtime and
wire source stage, byte-identical parser/work deduplication. No old
package edits. Reproduce with verified Blood0.0.22, LLVM/Clang19,
original schema protoc, own writable TMPDIR:
```sh
python generate.py --emit /private/source
python stage.py --stage-only /private/workspace
python verify.py --blood /verified/blood --native \
  --receipt /private/verification.json --capture /private/actual.json
```

## Final measured native results

Actual tested Blood0.0.22 (#22a8a91f, store vintage #97d9c993),
LLVM/Clang19. Strict 21 additional source pins plus complete prior
source/official runtime manifests, 248 exact staged file pins; all
three packages type-check and lint zero, VM2/2, native-release2/2 and
two deliberate external compiler denials (opaque Review literal and
sealed Prepared anchor access).

| Actual independently launched native case | App frames | Pruning bundle | Ordinary headers / bodies | Result |
|---|---:|---|---|---|
| Full one same stream | 456 | 317 verified including198 exact UTXOs | 115 /115 | Complete immutable original archival wire review |
| Early ordinary body during required first header ACK | 330 | 317 verified | first24 / 0 | Real invalid-order rejection; no new body/final review |
| Early ordinary locator before proof | 1 | no responses | 0 / 0 | Real invalid-order rejection; no review |

Full typed receipt records one same native bidi stream, actual challenge
Pong271, actual producer-received requests equal actual consumer sends.
Every actual application frame independently decoded with pinned original
schema/protoc and matched exact expected source bytes and prior separately
verified captured raw bytes. Full bounded pending continuation drains
[32,32,32,32,32,32,32,24,32,32,3]; early-body negative
[32,32,32,32,32,32,32,24]; early-locator zero. No runtime queue cap
increased and no extra protocol acknowledgement. Positive raw 456-event
capture `ACTUAL-COMPLETE-IBD.json` SHA256
`93bee72c5d15debdd9caa30d28b53a4cf1ac1be81febdac6211cc4ff5bfa9983`,
exact event 317 begins ordinary locator (prior complete same-point198 UTXO
root gate passed). Final `VERIFICATION.json` retains all three exact
actual raw native test outcomes, source and strict isolation evidence.
No complete trusted/UTXO/ordinary body actual source payload is embedded
in consumer input/binary or compiled into producer binary.
No synthetic traffic substitution, current or full consensus validation
or state apply. Source-only package, no local raw runtime artifacts.

# One native archive-only pruning bundle — compact proof, trusted data, UTXO

Original public Custom450 **skip-PoW** archive point206, relay657.
Actual independent native Blood HTTP/2/gRPC
`/protowire.P2P/MessageStream`, same bidirectional stream; explicitly
**not** a genuine historical captured peer, current normal proof,
public peer/network, physical pruning, full-node synchronization,
current/MLS/PMT authority, accepted-state write or importer. Both roles
use a dedicated non-network laboratory identity, no addresses or
transaction relay, literal 127.0.0.1 inside verified fresh network/PID
namespace. No Rust engine, wallet, funds, secrets, mining/broadcast,
discovery or public peers.

## Immutable original evidence

Official Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`. Exact public compressed
integration source `testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz`
SHA256 `b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`.
Both independent roles open exact canonical 3,056-row archived source
(pinned `27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2`)
and rederive prior opaque archival descriptor and trusted cover. Original
point206 canonical hash
`7e8da42b8fc06848695a2146822144978af24edc3cbdc18554e58d9c60afd860`;
original point UTXO root
`1daf1e647c567efc8946989647ec121efa636710ab7bb94feba62efe844f35a1`;
original sequence commitment
`50524b2ef3e631876d0e5a80d3071c58c96d43174affc86b697314f816255f31`.
No caller-provided authority flags or arbitrary self-asserted root.

Independent archive descriptor native proof math, actual original weighted
GHOSTDAG geometry, original trust metadata and original accepted-past
UTXO canonical wire oracle from previously independently checked packages:
- `archive-pruning-proof-descriptor-builder` descriptor
  `87319e6b7c30e6733d52779d64950dee1f661839316074ea2a935584d012ed06`.
  255 historical levels (254 down to 0), 471 references, 175 unique
  canonical headers. Current normal profile has 251 levels; its original
  decoder explicitly rejects the first historical level254. No truncation
  or relabeling as ordinary current chain.
- `archive-compact-pruning-proof-wire` exact source-bound producer and
  independent original archive wire receiver/weighted geometry,
  `5489cb3b490e1e9a267e04ac7960715a11fb3e7c3efbfbbd125a982073b4c89a`.
  Native producer generates frames from original canonical source, not
  preloaded independent protobuf frames. Consumer strictly checks actual
  received canonical encoding, every level roster/identity, weighted
  source graph geometry digest and original point root/sequence.
- `trusted-pruning-window-cover` and prior verified actual isolated
  `archive-trusted-witness-loopback` exact original raw pre-prune metadata
  cover `19fd25b3dd5c848defc00f9e409f1a547da62ca22ea0ad0d47e6d50860fff75a`.
  77 full metadata records, 7 original complete point/anticone block
  bodies, 43 canonical header-only chain entries. Metadata checked against
  exact independent reconstructed prior pre-prune metadata, original full
  body Merkle roots and original source roster. Original tiny DAA profile
  still misses 91 PMT sample occurrences, 13 unique; this review never
  claims complete PMT or trusted application authority.
- `archive-pruning-body-authority`, `archive-pruning-startup-plan`,
  `archive-pruning-checkpoint-lifecycle`: all 198 genuine original
  accepted-past typed UTXOs, exact independent archived chunk canonical
  wire SHA256 `fe1544d21548bba2cff15a756b71de5cc2ee255d00603c3be1be476144cc1d8c`
  (18,361 bytes). Native original strict chunk decoder + re-encode checks
  every original row and exact pinned wire. Independent bounded typed
  digest sorted by fixed canonical txid/index then length-prefixed raw
  MuHash preimages is
  `3a47f479e265f43ef7c94b506b9784b2dac2280c0ce85b011a5269498686055d`,
  distinct encoding from earlier eca5602a... accepted-state snapshot
  digest, same exact 198 rows. Native incremental original MuHash3072
  receiver enforces variable-width DB key ordering, no duplicate rows,
  actual original point commitment, one short chunk and Done. No original
  live state importer, active pointer or disk-backed database staged.

## One stateful native application stream

Exactly 317 ordered application frames, all independently generated
original-schema protobuf wire digests and actual original source
identities/roots pinned. Only after actual complete verified prior stage
does the client send the next request.

1. RequestPruningPointProof (48, request91), 255 response
   PruningPointProofChunk (64, response91, one per historical level) +
   PruningPointProofChunksEnd (65, response91). Original 131,473 response
   wire bytes; decode all actual received frames through exact prior
   archived compact proof receiver and weighted geometry; point/root and
   sequence must equal independent original sealed configured point.
2. RequestPruningPointAndItsAnticone (40, blank route), 56 responses:
   PruningPoints (47), TrustedDataChunk (66 ×3), TrustedDataChunksEnd
   (67), BlockWithTrustedDataV4 (51 ×50), DoneBlocksWithTrustedData (37).
   Same exact native archive-trusted receipt; 7 full, 43 header-only.
   No 99-entry continuation required for this real 50-entry scope.
3. RequestPruningPointUTXOSet (44, blank route, exact original point).
   Original field25 complete 198-row short chunk, then field34 Done,
   zero continuation ACK. Validate actual native canonical typed rows,
   exact original MuHash root, all three verified stages simultaneously.

Official exact Rust protocol source
`protocol/flows/src/v10/{request_pp_proof,request_pruning_point_and_anticone,request_pruning_point_utxo_set}.rs`,
`protocol/flows/src/ibd/{trusted_data,streams}.rs` and original
`protocol/p2p/proto/{messages,p2p}.proto`. Bounded single-stream mode,
unmodified original runtime cap, original previous verified continuation
adapter dispatches at most 32 response frames per handler/poll while
preserving actual protocol frame ordering. No extra wire acknowledgments,
unbounded input or external routes. Producer strictly refuses early UTXO
request and wrong point after legitimate proof and metadata; no UTXO
responses or final review.

## Reusable pure receiver and test

`kaspa.archive_pruning_bundle.prepare(source,trust_plan)` returns opaque
archived-only Prepared. `anchor(Prepared)` returns eight independently
source-bound read-only pins. `start(Prepared,now)` returns opaque
Consumer and exact first request. `consume(mut Consumer,raw,now)` takes
exact received outer envelope and returns optional exact next request
only after previous gate. `phase`, `review`, `report`,
`proof_frames`, `trusted_frames`, `utxo_frames` expose read-only
status and actual complete response envelopes from completed review,
not private authority or caller-constructed object. The consumer commits
the exact generated outbound requests into bundle transcript pin
`09e044e37060c5c7fd3930ac062f3c28b71db5c8e2943b374e8605744441b286`;
native actual harness independently compares real producer-received
requests with real consumer send log. Final review requires all 317 exact
events, original root and typed state, and exact prior compact/trusted
gates. Public current admission and PMT complete both false. Sent
requests from the actual record are retained by the harness rather than
inferred from expected values; downstream actual replay should consume
that direction-tagged evidence.

Independent `generate.py` checks previous official source oracle
and exact previous original archive metadata/body/checkpoint manifests,
emits original canonical headers and plan to both roles, independently
reconstructed trusted and UTXO frames to producer only. Consumer receives
no complete metadata/trusted body or UTXO chunk as preloaded input.
Binary/consumer-input checks exclude those full payload bytes. Actual
proof producer builds original wire from canonical source, no raw
proof frame file supplied to either role. Staged pure code omits unrelated
p602 compact snapshot link and current defender; exact previous
archive projection and read-only proof/UTXO observer suffix, no prior
source modification. Use verified Blood0.0.22 and LLVM/Clang19 with
dedicated TMPDIR:
```sh
python generate.py --emit /private/source
python stage.py --stage-only /private/read-only-workspace
python verify.py --blood /verified/blood --native \
  --receipt /private/verification.json --capture /private/actual.json
```

This bundle is archive wire evidence and canonical original state-root
review, not trusted history/PMT or ordinary state application. A public
ordinary TN10 synchronized source proof, actual current trusted metadata,
current MLS/finality/state gates remain missing. No arbitrary snapshot
substitutes for them.

## Final measured results

Actual native Blood0.0.22 (#22a8a91f, store vintage #97d9c993), LLVM/Clang19.
Strict staging 26 additional exact source pins (plus previous trusted
and official runtime source manifests), 237 exact staged file pins. All
three packages type-check and lint zero, VM2/2, native-release2/2, and
two deliberate external compiler privacy denials (Review forged literal,
sealed Prepared anchor read).

| Actual native mode | App frames | Compact proof | Trusted data | UTXO | Result |
|---|---:|---:|---:|---:|---|
| Full exact same stream | 317 | 256 | 56 | 2 | Complete same-point archived wire review; root and all198 typed rows match original |
| Wrong point after verified proof+trusted | 315 | 256 | 56 | 0 | Actual wrong point refused, no UTXO response or completed review |
| Early UTXO | 1 | 0 | 0 | 0 | Actual pre-proof UTXO refusal, no responses/review |

All three separate-process tests in isolated local network/PID namespace,
one native bidirectional stream each, real matching Pong271. Exact
actual producer receive equals consumer request bytes, independent
original-schema protoc decode and exact source-derived byte hash
comparison on all actual frames. Full and wrong-point cases drain
[32,32,32,32,32,32,32,24] bounded runtime continuation messages, without
changing fixed original runtime cap or protocol ACK behavior. Early case
zero drains. Full raw actual 317-event capture in
`ACTUAL-PRUNING-BUNDLE.json`, SHA256
`67438b50d44892e614fa4be9e4dbf049041e890e49cc915f377f6c1df66aa1a5`.
Actual event indices: 0 sends proof48, 1..256 receives compact proof;
257 sends trusted40, 258..313 receives exact previously verified trusted
response bytes; 314 sends exact point44, 315 receives original complete
UTXO chunk25, 316 receives Done34. Complete actual source/request evidence,
all measured negative outcomes and source/isolation receipts in
`VERIFICATION.json`; no raw scratch/compiler products or runtime
binaries shipped. No current, ordinary, trusted-history, PMT-complete,
physical-pruning, import or synchronization authority implied.

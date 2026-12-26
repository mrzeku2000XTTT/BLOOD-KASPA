# Original Rust pruning snapshot commitment and versioned SMT import differential

Rusty Kaspa **2.3.0**, commit
`2607c4629fe3eddad4e957247c6955358fc96e04`; Blood 0.0.22,
Clang/LLD19.1.7. Original Custom450 Devnet **skip-PoW archive** only;
not actual current or public historical peer state. No real state
adoption, persisted consensus status, UTXO/body execution, mining,
signing, funds, or public P2P.

## Actual original code executed

The independently pinned upstream selected source is compiled with
Rust 1.85.1 using explicit semantic adapters rather than a full Cargo
node. It executes:

- Original sequence-domain hasher macro, metadata verifier,
  compressed proof decode/encode and verification, actual SLO
  `StreamingSmtBuilder`, original `streaming_import` in full,
  original `DbSink` in full (branch/leaf/version/score-index
  behavior), and original `Consensus.import_pruning_point_smt`.
- Original synchronous chunk-shape and proof-sampling section
  extracted exactly from `SmtStream.next_chunk` (not the async
  transport or ACK scheduling). Original selected-chain inactivity
  shortcut function over independently derived actual known original
  canonical selected-chain header sequence.
- Original `write_utxo`, original MuHash element builder and
  combination/finalization, exact original U3072 multiplication,
  reduction and byte serialization. Original point/commitment
  **preflight prefix only** of `VirtualStateProcessor.import_pruning_point_utxo_set`;
  subsequent own-transaction validation, status updates and virtual
  state writes are not executed. The denominator-one inverse adapter
  is explicitly scoped to inserted-only snapshot products. No general
  arithmetic inverse/transaction processing claim.

The Rust adapters substitute a bounded single-chunk portable keyed
BLAKE3 implementation (all actual inputs below 1024 bytes), system
libsodium keyed BLAKE2b and ChaCha20 for the original crypto
dependencies, and sequential iteration for Rayon. Exact original
8 domains × 5 cumulative BLAKE3 golden vectors, original lane-key
golden, all 257 empty hashes (original build-time algorithm), MuHash
empty-root golden and both actual committed UTXO/sequence roots
pass. No Rust compilation of the complete external crypto crates or
node. Semantic local write batches only record the exact tuples
passed to database APIs, not physical DB bytes or crash behavior.
All original selected methods, preserved bodies and adapters are
source-pinned in `RUST-SOURCE-PINS.json`.

## Actual source and results

The original canonical headers are verified against the prior fixed
3,056-header source pin
`27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2`.
The point206 wire metadata/lane/UTXO frames come from the previously
actual same-running isolated native archive SMT/IBD stream, and
point602 from the actual earlier same-stream p602 proof/state lab.
Both contain independently reconstructed original archive data,
not actual historical/current public peer traffic. The separate
actual multipoint SMT receipt has byte-identical point206 and p602
SMT responses. All wire frames are exact previously independently
protoc-checked bytes; fixture generation validates actual hashes,
canonical source identities, selected-chain walk, typed unique rows,
and prior independent capture pins. No new network operation.

| Original mathematical evidence | point206 | point602 |
|---|---:|---:|
| Exact UTXO rows from received witness | 198 | 987 |
| Exact U3072 serialized accumulator | 384 B | 384 B |
| Original active lanes | 1 | 2 |
| Original modeled lane-version writes | 1 | 2 |
| Original modeled branch-version writes | 1 | 6 |
| Original modeled score-index writes | 1 | 1 |
| Original modeled metadata writes after root/count | 1 | 1 |
| Actual selected shortcut row / chain links | 3 / 66 | 401 / 67 |
| Original UTXO preflight point and root | pass | pass |
| Actual state import or current authority | no | no |

Blood independently reconstructs the version plan using a direct
top-down SLO tree (not the original Rust stack algorithm), recording
each stored branch prefix, internal/ collapsed node and exact max
descendant blue-score version, each lane's own version and each
chunk/score group's max seal depth and lane roster. All records
including the original simulated metadata row are compared, with
the original ZERO_HASH version namespace asserted in Rust. All
1,185 exact sorted typed MuHash preimages, original accumulator
bytes and metadata/header commitments match native Blood too.

- point206 normalized full snapshot digest
  `867d2bd47acacbe1b4a7a507477afa225441b5934796ba65eccb94eedfa01cb6`
  and version-layout digest
  `980619aa22cd2ad31a6c2e5052ceab5c5fe3a099da398bf2e9a756d25f344c78`.
- point602 normalized full snapshot digest
  `8c9e286e4ca61e3daa3b630d188ea800ad710e645b326a738c55455fa11a099d`
  and version-layout digest
  `4878354dc9ecbb76d66224114d3d7338587f70067a242b591896f827ae752c0a`.
- Separate explicitly synthetic six varied-score lanes, 3 chunks,
  last-bit twins exercise depth255 and version-score maxima:
  513 branch records, six score groups, six lanes, one metadata
  marker (526 modeled writes) exactly match the original Rust
  streaming engine. No real header or commitment authority in this
  synthetic control. Normalized synthetic plan digest
  `14178b96d67f1f518acd8e973fccc23db30ba5649cd0c8ec75b7211e3795abdf`.

## Measured original caller/low-level boundaries

1. The actual original outer SMT importer checks expected point,
   streamed root and count before its metadata row, but assumes the
   caller already authenticated parent/shortcut/payload sequencing
   metadata. Actual controlled wrong payload metadata is accepted by
   the low-level path, while the original caller's
   `verify_smt_metadata` refuses it. The wire/root binder must run
   before issuing a verified plan; never confer trust from store
   marker presence or root alone.
2. A modified unsampled second lane of actual p602 passes through
   the stream builder but fails the final root check. Original
   semantic branch/lane/index writes can already have been staged
   before that failure; **no metadata write** occurs. Actual IBD
   publishes the stable flag only after successful import. This
   model does not assert physical DB atomicity or actual stable
   state; our Pure Blood plan exposes layout records only after
   verified mathematical point/header/sequence/root/typed MuHash
   checks. Wrong point, sampled proof, count, ordering, duplicate,
   incomplete and excess entries refuse as measured.
3. Changing the actual sampled inclusion proof terminal from
   Collapsed to CollapsedOther while keeping its depth/siblings and
   adding arbitrary foreign leaf fields still verifies in original
   Rust for both points. In the original `compute_root_inner`,
   supplying the queried leaf seeds the proved root with that
   actual queried key/leaf independent of the foreign-terminal
   fields. This does **not** permit changing the committed queried
   leaf; the root still binds it. Existing Blood intentionally
   rejects this noncanonical inclusion terminal, and the new
   exact native test confirms the refusal. This is a measured
   **acceptance/shape difference**, not proof of a bypass or full
   byte-for-byte malformed-input compatibility.
4. The exact original selected wire-parser fragment accepts the
   actual two positive lane rosters and rejects an absent required
   first sample. For actual p602, arbitrary bytes inserted into the
   second lane's **unsampled** proof field are discarded by the
   original parser (proof becomes None). Existing Blood requires
   that field empty, and native Blood rejects it. This is a second
   deliberately stricter shape difference, not a claim that the
   original accepts an uncommitted lane: final root verification
   still applies. The original exporter clips active score range;
   the new review explicitly validates each score. Authentic
   current non-genesis snapshots remain unavailable.

## API and checks

`kaspa.snapshot_math.review_snapshot(pins,point_pre,parent_pre,shortcut_pre,
metadata,lanes,chunks,rows)` binds canonical header hashes and first
parent, checked candidate shortcut score, sequence metadata, sampled
proofs, lane bounds/order/count, exact SLO root/layout and typed
MuHash root. It returns opaque read-only `Review`; `report`,
`branches`, and `score_indices` provide diagnostic copies.
Independent original fixture construction verifies the true selected
shortcut path, but the general pure entry point **does not establish
historical chain qualification or closest selected shortcut
authority**. Both header and snapshot admission remain unavailable;
`current_import` always refuses. Bound 1024 lanes/2048 UTXO rows,
65536 layout nodes and 1024 chunk groups; these are safety ceilings,
not throughput benchmarks or network coverage.

Fresh native3/3, VM1/1, check/lint zero and two external privacy
refusals against forged review or sealed field. The actual native
test contains both exact original snapshots and seven malformed
snapshot refusals. The synthetic native test binds the entire
deep-branch original layout. The original reference executes 23
explicit refusal controls plus measured caller/format differences
and genuine positive wire checks, and all 40 original BLAKE3
incremental golden results. Original output deterministic on
repeated comparison. The exact compressed full comparison includes
the original per-point semantic records and synthetic layout.
As previously documented point602 compact MLS proof comparison
against p402 remains unfavorable; none of these math checks
changes that authority gate.

Reproduce with existing checksum-pinned Rust/Blood/Clang toolchains
and a compatible local libsodium.so.23 (reference library SHA256
`85e2e494494f4f50c4b6d2b4ae90e885da1bfdefd52c4cc5767fd10abff62505`;
not shipped; no external network). Example:

    python3 run_reference.py --stage /path/to/scratch --rustc /path/to/rustc
    BLOOD=/path/to/blood python3 run_blood.py --stage /path/to/scratch --engine vm
    BLOOD=/path/to/blood python3 run_blood.py --stage /path/to/scratch --engine native
    BLOOD=/path/to/blood python3 run_blood.py --stage /path/to/scratch --engine privacy

The last original selected source and independent fixture pins, exact
derived comparison and toolchain receipt are source-only, with no
previous source edits. Primary pinned upstream source:
https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/smt-store/src/streaming_import

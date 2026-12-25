# Scaled wire-to-MLS and pruning snapshot consistency gate

Blood 0.0.22; Rusty Kaspa v2.3.0 pinned commit
2607c4629fe3eddad4e957247c6955358fc96e04. This is a **source-staged
extension** of exact previous kaspa_scalable_pruning_proof_context,
not a duplicate namespace/package in one workspace. Stage its
unchanged context.blood, coloring.blood and apply.blood at exact
hashes in run_tests.py, add mls_gate.blood and state_gate.blood,
use this package manifest. No previous source file edited.
Current fixed-PoW proof wire can feed scaled actual weighted proof
geometry. Conditional MLS comparison uses exact source decision
order and independent actual local configured-genesis defender
where available. An actual original non-genesis archive snapshot
links real UTXO and SMT stream arithmetic to complete independently
reconstructed selected history **only in explicit skip-PoW archival
scope**. No ordinary current proof adoption or physical import.

## Current proof wire and exact MLS conditions

- from_wire(ProofReview,independent_source) consumes prior opaque
  actual proof wire observer, not caller-provided GHOSTDAG results.
  Derive exact canonical headers and ordered level rows from wire.
  Require 251 levels, bounded unique sources/references, exact
  declared point as last level0 header, independent KBSCUR01 source
  pin, actual measured declared-target PoW for each ordinary header
  and exact prior scaled weighted GHOSTDAG/parents/tips/depth-M/2M
  geometry. Current TN10 M1000,K124,max250 unchanged. WireGeometry
  still lacks historical accepted DAA/PMT/predecessor authority.
- bind_genesis_base(WireGeometry,Root) requires actual prior opaque
  genesis_wire_pruning.Root from independently validated isolated
  official genesis proof/empty UTXO stream, exact immutable configured
  genesis only. No arbitrary "already trusted" base flag.
  ordinary_base_available refuses; no ordinary current local
  defender proof authority is available.
- compare_current_conditional(base,candidate,defender_relay,
  challenger_relay) requires this opaque genuine local configured
  base and independently computed candidate proof geometry. Shared
  canonical header IDs, raw bytes and metadata consistency across
  distinct source tables checked. Canonical relay identity, actual
  fixed target PoW for ordinary headers, declared matching pruning
  point and bounded score checked (genesis special case).
  Cumulative relay work remains claimed, not authenticated history.
  Exact pinned source comparison first qualifying common level in
  ascending order (challenger selected chain, defender anywhere
  in same level), saturated U192 work differences plus period work,
  equality favors defender. Then configured-genesis fallback, then
  descending higher threshold fallback, otherwise NotEnoughHeaders.
  Conditional superiority cannot authorize import. Shared actual
  header hash, not same row index, links distinct source tables.
- compare_archive_full_rules applies all source comparison branches
  to exact actual original source/geometry and actual original
  selected-chain relay relationship, never current proof. Private
  numerical comparison cannot be called by external consumers.
  Actual common, reverse/equality, shallow NotEnoughHeaders tested
  with real original archive proof projections. Shallow zero-period
  case is arithmetic-only, not a real relay claim. Actual configured
  genesis fallback tested. Higher-threshold fallback implemented
  in exact source order, no genuine disjoint proof fixture exercising
  it in available data; not claimed measured current acceptance.

- from_archived_projection(source,header_witness_pool,level_rows,point)
  supports the previous diagnostic archive wire observer's actual
  canonical header pool and explicit ordered 255-level indices.
  Independently recompute each witness preimage/hash, remap every
  identity to immutable complete original source, reject duplicate,
  unused or out-of-range rows, independently derive weighted levels.
  Native tested on real original point206, canonical witness pool
  deliberately reversed relative to original source-table order:
  exact full geometry digest matches, duplicate roster refuses.
  Archived max254 cannot be relabeled current max250; never import.

Pinned primary source:
[proof validation and compare_proofs_inner](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/pruning_proof/validate.rs),
and prior [scaled proof context](../scalable-pruning-proof-context/README.md).
Actual isolated root and observed frames independently pinned in
[genesis wire authority](../genesis-wire-pruning-authority/README.md).

Actual official genesis proof mapped through expanded geometry:
KBSCUR01 e2aa81b4549984882dfd155288aa694e11b5ea4cfb0954919f9394c07960ed5c,
one unique configured genesis, all251 levels and references.
Actual prior root and separate scaled geometry feed conditional
genesis comparison; no ordinary accepted state inferred.

Negative: genuine original captured current header row7, exact
canonical ID and true fixed target PoW, inserted *only as an
explicitly invalid constructed cropped proof wire test* in place
of level0 header in actual genesis framing. Sealed wire codec
completes that synthetic framing; scaled current M1000 proof
geometry refuses. Negative wire not claimed received, mined or
genuine complete proof. Independent real-header crop source pin
bf8dd57c5d4ccb2abca6a7ada362ec4210fe46cff5fd7b1f5e8e093bfeb3900e.

## Actual archived point206 state wire composition

verify_archive_snapshot(s,geometry,archive_apply,input,
independent_snapshot_pin) accepts only exact original archive
Scope from opaque complete source, independently derived geometry
and opaque ArchiveApply layout. Check exact source/geometry pins,
original canonical point, actual selected context and exact
inactivity shortcut from derived complete selected history.
Decode all three actual reconstructed canonical header wires
and verify identity and known work/score/bits/sequence/pruning
fields. Replay native UTXO and native KIP21 SMT streams through
actual prior opaque sessions, including ordered data/terminal/ACK,
incremental MuHash, SMT metadata and sampled cryptographic inclusion,
full streamed root. Derive SMT ContextPins from actual computed
selected context and inactivity shortcut, not caller anchor flags.
Both final roots must match actual canonical original point
header commitments. Return opaque ArchiveStateLink, report selected
history bound in original archive only, current state/import false.

State input is **reconstructed exact known original archival wire**,
not a captured peer stream:
- Prior original fully accepted-past archive point206, 198 typed UTXOs
  and verified original state commitment:
  [archive pruning body authority](../archive-pruning-body-authority/README.md),
  [archive checkpoint lifecycle](../archive-pruning-checkpoint-lifecycle/README.md).
  Reuse exact prior independently official-protoc-encoded original
  UTXO chunk bytes, no generated funds or signatures.
- Prior KIP21 mathematical proof actual original point206
  [exact reconstructed SMT wire](../kip21-smt-proof-stream/ACTUAL-ARCHIVE-P206.json),
  SHA256 91785ac1c378b3dc4a9e77d0e2d8fec3444e4cc9025dcd9594398e114f52ec0e.
  Independent point/parent/shortcut and one exact original active
  lane, metadata, sampled inclusion and full lanes root.
- Independent snapshot KBASW001 SHA256
  4e5b1b97a409d1f9450e1547274a88316d84183919ec8bbd70d70c6a3644f889:
  three u64 LE group counts, each exact frame u64 LE length + bytes,
  groups point/parent/shortcut canonical wires, UTXO outer frames,
  SMT outer frames. Self-repin cannot override original canonical
  identity or independently derived selected history.

Actual original point
7e8da42b8fc06848695a2146822144978af24edc3cbdc18554e58d9c60afd860,
198 original UTXOs, header UTXO MuHash
1daf1e647c567efc8946989647ec121efa636710ab7bb94feba62efe844f35a1,
header sequence commitment
50524b2ef3e631876d0e5a80d3071c58c96d43174affc86b697314f816255f31,
one active lane, SMT root
89e27316bd419e77fc3f97f767c0221d36d08df4f360f7fa6e43771d4c6ec277.
Actual prior proof geometry and retained selected history freshly
recomputed. Replacing exact derived shortcut by point parent and
self-repinning still refuses.

check_current_snapshot(WireGeometry,Option<UtxoReview>,
Option<kip21_smt.Review>) links actual opaque matching root reviews
to exact current proof candidate canonical point/UTXO/sequence
when available; mismatched roots/points refuse. Only consistency:
it cannot prove omitted accepted current selected ancestry,
processing pruning state, DAA/PMT or correct current inactivity
shortcut. No current-state issuer. Actual official genesis UTXO
review matches, SMT absent (official genesis refusal), no ordinary
snapshot inferred.

## Verification and actual current limitation

**VM2/2, native4/4; check/lint zero; four external compiler denials.**
Independent generator --check exact fixture reproducibility.
Native actual point206 storage + KIP21 cryptographic linkage and
actual larger archive2200/2604 proof comparison in one native run.
Actual current crop refused and actual configured genesis wire
positive on VM. Source/fixture hashes and independent keys in
source-receipt.json; each new source file under 512 KiB. Stage
previous exact original header checkpoint via its bounded
materialize.py only for native scale test.

Actual full ordinary TN10 proof unavailable in existing local
immutable data. All 251 captured current headers declare the
same pruning reference 640d362f… absent from capture, not a complete
proof/trusted context/state export. Original Go-reference archives
explicitly skip-PoW. Pinned official Rust RequestPruningPointProof
is a P2P flow; fresh isolated actual genesis reference provides
only configured genesis proof and empty UTXO, explicitly refuses
genesis trusted anticone and SMT metadata. A public read-only
block header endpoint could supply a missing header, not full
authenticated proof, actual processing pruning, complete sampled
DAA/PMT, accepted selected/sequence and state context. No new
public query or peer. Genuine non-genesis proof/trusted snapshot
still needed; not fabricated by re-pinning current evidence.

Reproduction:
~~~sh
python3 generate.py --check
python3 run_tests.py /path/to/blood vm
python3 run_tests.py /path/to/blood native
python3 run_tests.py /path/to/blood privacy
~~~

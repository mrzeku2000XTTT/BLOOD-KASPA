# Exact official header-first archive depth replay (rows0–692)

Extends the previous verified Blood depth algorithm's supported complete graph from 512 to 693 by using the exact previously tested scalable GHOSTDAG source, with deterministic source overlay. Pinned stable Rusty Kaspa v2.3.0 `2607c4629fe3eddad4e957247c6955358fc96e04`. No original module changed. No current consensus state, network, ledger write, physical pruning, signing or funds.

## The important processing-point distinction

The genuine source archive records canonical headers/bodies, not the original producer's per-header adopted processing pruning point or depth-store chronology. The separately verified exact native qualification of source row691 gives *header-declared* pruning point206, independently derived sample602, parent688 and ordered source blocks690/687/689; it does not attest that the original producer had adopted point206 when it processed row691. This package explicitly refuses any request to assert the producer's adopted point even if the claimed ID equals the declared point or genesis.

There is nevertheless a source-exact, deterministic **official Rust reference test replay schedule** for this original fixture. The pinned `goref_custom_pruning_depth_test` calls `json_test(..., false)`. Its directory contains only `blocks.json.gz`, no `proof.json.gz` or imported pruning-point/trusted state. The pinned test processes all ordinary headers using `Block::from_header_arc`, waits for header-only status, and only then reads the missing bodies. Original `Block::from_header_arc` creates empty transactions, original `is_header_only` checks this emptiness, and original `HeaderProcessor.queue_block` returns immediately to the result channels for header-only tasks; it does not forward them to body processing. The original consensus initialization calls virtual init, whose pruning point store initializes at configured genesis. Original virtual processor sends pruning `Process` only on virtual state changes and original pruning worker advances the adopted point only on those messages; no body/virtual route is generated during the header-only phase. Therefore **under this source schedule, not an assumption about historical producer behavior**, processing PP is initialized genesis throughout header phase, even after original header declarations first change to row206 at row657.

The verifier checks all of these exact source conditions and compiles the original `Block::from_header_arc`, `is_header_only`, actual header-queue routing predicate and exact original genesis pruning-store setter in a narrow typed routing harness: 692 header-only returns, zero body routes, processing point initialized genesis. This is not a full Rust node execution. The prior native qualification exact suffix `438f78a377f459062a3cc976dc602b32660f30b6bb120ac4b1b2a17ff077574c` (437582B) and canonical header pin `d4b894532232c80f0ab76ef9ed819f2b235e8a393c2042f491ebf2e8d18a36e4`, prior native result digest `0d0f1c9162ea64f62fc45c9d9370fea026ca4450a0b40b1244ea2badd9a08007`, confirm identical actual source and declaration. This narrow component reuses the exact prior qualification artifact/header pin, verifies the previous pinned report, independently recomputes all original header identities/work/selected/coloring and depth points; it does not re-execute the full earlier qualification or publish an opaque qualification join. The runtime may compose the separate opaque depth `Replay` with the existing genuine qualification receipt subsequently.

## Actual native depth test

`kaspa.header_first_depth.review_reference_replay(exact_qualification_suffix)` consumes only the exact pinned source envelope and header roster; there is no caller-supplied effective-PP parameter. Recompute all complete source GHOSTDAG/work and header bindings and call the exact frozen previous Blood depth algorithm with source-schedule initialization. `reference_receipt` and `reference_frames` expose original effective *reference schedule* processing point, declared point, selected parent and both depth markers. `require_producer_adoption` always refuses because no authenticated producer chronology is available. Receipt flags: `header_first_reference_schedule=true`, `archive_scope_only=true`, `archive_pow_skipped=true`, `reference_depth_gate_passed=true`, `producer_adoption_known=false`, `full_header_valid=false`, `current_authorized=false`. Scope is Custom450 original header-only schedule with skip-PoW, not current TN10 or complete block qualification.

| Original row | Selected | Declared point | Reference processing point | Merge root | Finality point |
|--:|--:|--:|--:|--:|--:|
| 656 | 651 | 0 | 0 | 524 | 451 |
| 657 | 655 | 206 | 0 | 530 | 456 |
| 688 | 686 | 206 | 0 | 558 | 487 |
| 691 | 688 | 206 | 0 | 563 | 489 |
| 692 | 688 | 206 | 0 | 563 | 489 |

Row691 and row692 exact original sibling IDs differ; both original body contexts share parent688 and ordered blue source roster [688,690,687,689]. Merge root563 hash `d23e809417b3801f3d20b5fd5b661667c702f6a2cbc0df0488be2eac05cb79ae`; finality489 `dedde5373fc65acf84304c196ee2ccb004b47588feef6eab3b7dd0c0f71197e2`. No real red blocks in this original source prefix. No claim that either sibling's original producer processing PP was truly genesis or 206.

12 clearly synthetic **post-adoption processing schedules** use complete small actual recomputed DAGs, including a non-genesis adopted point transitioning from ORIGIN to exact strict-equality boundary, a later processing-point movement, a point in the DAG but not selected chain, a genuine kosher-red rescue at synthetic point2, two depth rejections and one pruning-ancestry rejection. Synthetic states never become archive or current authority.

## Reproduce and proof

Run from package under `blood-port`, with pinned verified Blood0.0.22, Rust1.95 and native Clang/LLD. The previously verified `next-tn10-historical-consensus-qualification/make_qualification.py` generates the exact suffix if necessary; the suffix, complete current source and prior verified receipts are read-only. 

```
python3 overlay.py --repo /path/to/BLOOD-KASPA/blood-port --check
BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 python3 verify.py \
  --upstream /path/to/pinned/kaspa-v2.3.0 \
  --qualification-suffix /path/to/qualification-archive-suffix.bin \
  --prior-qualification /path/to/BLOOD-KASPA/blood-port/next-tn10-historical-consensus-qualification \
  --native --evidence /tmp/header-first-depth-evidence.json
```

Exact actual original depth/pre-pruning/red merge methods compiled for all 693 source frames (692 non-genesis) under the source-proven header-first replay schedule, plus 12 synthetic cases. Independent Python complete chain/depth oracle matches every frame and failure. VM13/13 and native14/14; both check and lint zero; no failed/skipped/refused tests. Native alone runs the large actual source envelope, while VM evaluates the bounded post-adoption synthetic and missing input checks. Preserve precise distinction from actual missing historical producer processing-point transcript and current TN10.

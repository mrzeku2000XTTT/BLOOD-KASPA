# Archive contextual depth, finality and pruning (Blood)

This package ports the selected-chain depth and bounded merge checks against a
pinned **complete original Custom450 historical header prefix**. It validates
archive reference context, not a synchronized node's processing or validity
database. No network calls, live proof adoption, mining, transaction submission,
or state writes occur.

## Authority and scope

`open_depth_history` requires an opaque previously checked `Source` from
`scalable-pruning-proof-context`, the independently exact 1,856,474-byte
KBSPS001 SHA-256
`27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2`,
and 3,056 original headers in their canonical order. The separately pinned
original Rust fixture is
`testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz`
(SHA-256 `b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`).
Original protocol data explicitly uses **skip PoW**, with K=20,
merge-set limit=64, merge depth=128, finality depth=200, pruning depth=450.
No custom current-network parameter profile can enter this adapter.

- `open_depth_history` recomputes original complete GHOSTDAG selections, work,
  scores, pruning samples and header-declared pruning references. It compares
  forward/cache-based depth to an independent strict backwards depth floor at
  each non-genesis source row, and checks actual merge-set ancestry.
- `reference_anchor` binds the specified original source + historical tip to
  that tip's checked *declared* point and known-header prefix. A modeled
  processing point is **not** an observed node-global pruning point.
- `contextual_candidate` checks an exact original candidate ID with known
  parents, at least one parent in the processing point's future, selected-chain
  ancestry, strict depth distance/equality, and bounded merge/red guards.
  It can diagnose a genuine header with a DAG-future parent whose selected
  chain does not contain the point; ORIGIN is not a valid block hash.
  It is not a new block acceptance API.
- `reference_finality` names a deliberately narrow singleton virtual tip
  model (selected tip blue score + 1). The last-known point is a known-header
  prefix proxy, not Rust's `status.is_valid()`. It computes the double
  finality rule *conditionally* and does not return live authorization.
- `runtime_finality_authority` always refuses without authentic block-status
  authority. `promote_depth_current` always refuses. The opaque history,
  processing anchor and unavailable current token cannot be constructed by
  external packages.

The historical fixture is all blue. The merge-set red guards are actual Blood
implementations, with explicit **synthetic pure exercises** for direct
ancestor, kosherizing-blue-only, rejected red, and ORIGIN scenarios. No
historical red coverage is claimed. A genuine current fixed-proof source from
the existing verified fixture is positively parsed and then refused by
this archive-only context adapter; it cannot cross the original source scope.

Pinned Rust v2.3.0 reference (commit
`2607c4629fe3eddad4e957247c6955358fc96e04`):
`consensus/src/processes/block_depth.rs` (strict selected-chain walk,
origin/below-depth/pruning-distance and kosherizing blues);
`consensus/src/processes/pruning.rs` (epoch sampling and expected
header pruning point);
`consensus/src/pipeline/header_processor/pre_pow_validation.rs`
(pruning violation);
`consensus/src/pipeline/header_processor/post_pow_validation.rs`
(bounded merge depth and red ancestry);
`consensus/src/pipeline/virtual_processor/processor.rs`
(virtual finality and pruning history checks). Actual status and moving
processing-point persistence remain separate missing runtime evidence.

## Reproduce

Use Blood **0.0.22** with the native toolchain configured, plus Python 3.
From source checkout, run `./test.sh`. The first step restores the exact
absent-only, bounded, checksummed fixture from the existing
`scalable-pruning-proof-context/checkpoints` source material; this binary is
not duplicated in this package. `generate.py --check` independently reads the
original archive and canonical source, validates hash, work, score, ancestry,
sampling and backwards strict-floor context, and checks the small source
receipt / expected Blood vectors. It never reads runtime Blood output.
`stage.py` stages existing source files with SHA checks and exact manifests
and verifies `STAGED-SHA256.txt`. No dependency fetching or installers.
The runner executes type check, lint, three VM tests, four native release tests,
and four external compiler-negative privacy probes.

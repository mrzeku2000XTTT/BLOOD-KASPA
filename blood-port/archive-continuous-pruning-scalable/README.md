# Scalable exact original Custom450 archive through source2054

Blood0.0.22 / pinned Rusty Kaspa v2.3.0 commit `2607c4629fe3eddad4e957247c6955358fc96e04`. Original public fixture `testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz`, archived SHA in independent receipt. This is exact known **skip-PoW historical** replay, not live admission, physical pruning, production status, MLS, signing, funds, or persistent state writes.

The core native cryptography, GHOSTDAG order/coloring, sampled DAA/PMT, parent layers, per-body and ordinary transaction validation, reward/fee, MuHash and sequence logic come from earlier checksum-pinned shared source. `engine.py` stages the same earlier implementation under a distinct namespace. New code:
- Expands exact source boundary to 2054, and stage-only active-chain marker cap to2048 without editing earlier files.
- GHOSTDAG retains each parent's exact coloring context until its last direct-edge use (conservative, since selection is independently computed), then releases the context; actual color/order/work/score output is unchanged.
- Reuses one verified native GHOSTDAG to derive pruning samples and point per original source header, rather than rebuilding a second full graph. Anchors exact canonical complete ordered source header preimage pin `26fe5fd0829f02ae1e5dff4a7c8fc0c6bc76aaa4c839f53a682e071fa4f7be50`; each actual body Merkle root matches that pinned header. Derives and validates all real historical pruning references, same archive-only parameters K20/P450/F200.
- Replays from sealed original 320-body proof and exact prior point316 state. Precomputes last selected-parent use from actual checked topology; drops full accepted state and full sequence branch when no future child can need it. Retains lightweight per-row frame/verified sequence marker plus 17 selected exact root checkpoints and initial anchor316. The previous exact 1052-row prefix digests agree. Historical state of a dropped row is intentionally unavailable instead of fabricated. This is bounded in-memory proof, NOT persistent archive.
- Full endpoint index and MuHash rebind at every retained checkpoint. Exact original closure through2054 includes 1,734 child transitions321..2054 and 1002 new beyond1052; 3,132 additional accepted source evaluations, 46 additional own nonzero storage mass cases. Independent complete source oracle computes all 2,055 roots, 1,843 genuine unique Schnorr witnesses and5,630 accepted source evaluations without declines.
- Actual topology has only four simultaneously needed selected-parent sequence branches. Independent retained-state resource oracle predicts 21 peak full retained states (including requested checkpoints and current selected frontier), not 1,734 ever-retained full states. Earlier 320 proof is fixed upstream prerequisite, not included in the new frontier metrics. Full active sequence receipts still check expected historical shortcut marker against already verified exact per-row marker.

| New original source row | Historical point reference newly reaches | Accepted-state rows |
|---|---:|---:|
| 1252 | 802 | 2285 |
| 1452 | 1003 | 2685 |
| 1652 | 1202 | 3085 |
| 1855 | 1403 | 3491 |
| 2054 | 1601 | 3874 |

Row2054 root `4a534a24805487fe8ad420e1249d45faae06fa39f1c2d58654a0a98687c5a6c2`. Separate exact source and pointed state roots, canonical digest and sequence are bound. `advance_at` verifies first source appearance, previous selected parent's point, ordered candidate traversal and pointed history queues; sibling references are not another first advancement. The earlier point206 transition is separately validated structurally by this complete context; point206 full typed state is supported by prior separate point206 package, not fabricated by this later state storage. All actual header target failures remain failures under historical skip-PoW corpus policy.

## API

`kaspa.archive_scalable.replay(seed,source2054)->Result<Proof,Error>`, with exact pinned original source only. `frames`, `at`, `context_at`, `prune_at`, `source`, `retained`, `peak` (full retained-state/sequence branch counts), `state_rows`, `state_receipt`, `advance_at`. 17 exact retained checkpoint source rows listed in receipt. `request_network_adoption` always refuses. Diagnostic receipt types are not import capabilities. Separate package privacy checks protect opaque Proof and network adoption.

## Reproduce

`generate.py` uses independent exhaustive bitset ancestor/anticone cardinality with original canonical header/body source and previous independently audited arithmetic/crypto oracle, discarding unneeded duplicate per-row full Python state lists. It compares prior exact 1052 digests/states. The raw generated source fixture 4,639,111B SHA `61e51e5899446e243bdfe57f1308f9db78dc40cf4a938bfde0c7a0badd1307c9`, raw independent receipt 2,584,514B SHA `91ff96c22ddabf883dc1c962e3f06e52753d97d2d2b15b44dbe4852cb5fd7b0c`, are restored by `python materialize.py` from deterministic gzip mtime0 ASCII chunks each <512KiB. Refuses any existing different bytes or nonregular target. `python materialize.py --verify-only` verifies without writing. After restore `python generate.py --check --fixture /tmp/exact-original-source.blood.native` independently checks exact receipt and roster bytes and generates exact source fixture. 

`ENGINE=vm bash run_tests.sh`, `ENGINE=native bash run_tests.sh`, `ENGINE=privacy bash run_tests.sh` with validated Blood0.0.22 / Clang/LLD19.1.7 native toolchain and offline environment. Set TMPDIR to workspace scratch. Runner stages previously verified exact source and deterministic changes, no dependency network. VM covers small original source and corrupted source pin; native tests cover complete original sequence/state/pruning and retention oracle. See verification.log for actual runs and limits.

Scope: exact known original all-blue archived source, bounded actual one-input v0 standard script class, custom original Devnet params. No live consensus or actual pruning import, no arbitrary DAG/state/transaction support.

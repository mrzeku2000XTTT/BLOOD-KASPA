# Complete original 5,000-source Custom450 historical archive

Blood 0.0.22, Rusty Kaspa v2.3.0 commit `2607c4629fe3eddad4e957247c6955358fc96e04`. Exact source `testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz`: all 5,001 original rows, genesis plus 5,000 source blocks. SHA256 b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970. Original custom Devnet **skip-PoW** corpus only. No production consensus admission, live current-chain proof, physical pruning/import, mining, wallets/funds, or persistent state writes.

## Complete exact original source, shared staged engine

Uses checksum-pinned earlier scalable source in `engine.py`: same native header/body/hash/PoW evaluation, GHOSTDAG, sampled windows, parent-layer reconstruction, transaction/context/signature/mass rules, reward, sequence and MuHash, same bounded retention. New scope 5,000 source rows / 5,001 vertices. No copied large runtime source or previous file edits. Original 8,192-row UTXO index cap remains unchanged (actual independent maximum6,820). Stage-only 2,048 marker cap from scalable module is enough (original maximum selected-parent path1,644). Exact source canonical preimage pin `7c2cfe11b0f037d3f5e36990cfbef1ca6c81c2407a4967472ac43c4eb36f6905`. The native original 320-body sealed prefix and exact seed state316 are the same verified prerequisite; no caller-supplied later rooted states. Previous scalable prefix frame/context digests must match through2054.

`compact_roster.py` stages exact generated private source hash and selected/child/merges conditions into 64-entry dispatch helpers; checks exact increasing row roster and preserves every original literal clause byte-for-byte. `stage_fixtures.py` stages canonical original sources in bounded fixture assembly functions. GHOSTDAG discards complete coloring contexts after last direct-parent reference; accepted-state/sequence branches retained only until last selected-parent use plus exact root checkpoints. Actual complete per-row verification still occurs, but dropped full state isn't available after replay. Source retains requested 46 exact typed-state checkpoint records plus initial seed; independent peak resource oracle 50 full retained states / 4 sequence branches. Prior fixed 320-body proof not included in these new frontier counts.

Independent complete original replay (separate audited Python cryptographic arithmetic, independent exhaustive bitset ancestor/anticone cardinality) verified 5,001 canonical original roots, 4,789 unique genuine historical ordinary signatures, 14,582 accepted source evaluations, zero declines. Additional 2,946 original rows after2054, 8,952 accepted source evaluations. Native test passed all 4,680 continuous child transitions321..5000 (4,680 own ordinary evaluations and14,286 accepted source evaluations), exact earlier2054 prefix and entire independent frame/context digests. VM1/1, native2/2, privacy3, check and lint0 passed; see verification.log. Actual full immutable active-lane sequence checked against each original canonical root; original declared difficulty target failures remain failures under original skip-PoW policy.

## All 22 non-genesis original pruning point references

| First original source row | Old→new referenced point | Source accepted-state UTXOs |
|---:|---|---:|
| 657 | 0→206 | 1096 |
| 855 | 206→402 | 1488 |
| 1052 | 402→602 | 1885 |
| 1252 | 602→802 | 2285 |
| 1452 | 802→1003 | 2685 |
| 1652 | 1003→1202 | 3085 |
| 1855 | 1202→1403 | 3491 |
| 2054 | 1403→1601 | 3874 |
| 2255 | 1601→1802 | 4075 |
| 2455 | 1802→2002 | 4276 |
| 2653 | 2002→2200 | 4474 |
| 2852 | 2200→2401 | 4675 |
| 3055 | 2401→2604 | 4874 |
| 3254 | 2604→2803 | 5073 |
| 3456 | 2803→3007 | 5275 |
| 3652 | 3007→3201 | 5474 |
| 3853 | 3201→3403 | 5673 |
| 4055 | 3403→3602 | 5874 |
| 4252 | 3602→3801 | 6070 |
| 4456 | 3801→4004 | 6273 |
| 4654 | 4004→4202 | 6476 |
| 4853 | 4202→4403 | 6675 |

Source5000 retains actual referenced point4403. Complete original terminal accepted-state count **6,820**, root `d7df22329382de0efe38fe859c6837d8d1bcf34cfabad4fce9ebffc18bd77d36`, sequence `f0abd9daef373e9a3c37194ffc107388c0113dfecd7d6db2d4699b29b75af40c`, canonical typed-state SHA `03f242278b242687d361b3dbbb51aa7a5b0d605f7d464d6663d6c32f5254c49b`. Prior independently rooted later source boundary witnesses agree via canonical source. Historical source and referenced point state roots/sequence/digests are checked at each subsequent actual first advance (21 advances after657) and at final5000. The first 657→206 reference is structurally recomputed and checked; complete earlier point206 body state was verified in the previous point206-specific module, not fabricated by this suffix state API. No physical pruning pointer changes or deletion.

## Staged API

`kaspa.archive_full.replay(seed,source5000)->Result<Proof,Error>` sealed proof from exact original source and same fixed earlier native prefix. `frames`, `at`, `context_at`, `prune_at`, `source`, `retained`, `peak` full retained-state/sequence branch counts, `state_rows`, `state_receipt`, `advance_at`. Only the 46 exact retained requested later checkpoint rows are answerable as full typed-state rows; every suffix row still has exact lightweight frame and context. Earlier prior state lookup limited to its proven subset. `advance_at` exact earliest original point appearances after row657, validates selected-parent previous point, pointed recurring history and ordered transition, separate rooted state; sibling reference is never new advancement. `request_network_adoption` always refuses. Private constructors enforced; public diagnostics do not confer authority.

## Reproducibility

`generate.py` invokes exact SHA-pinned prior independent generator with explicit full-source scope and prior-receipt prefix check; pure Python independent complete canonical source and signature replay, not native output as golden. Initial independent full computation completed and recorded. For independent `--check` on clean checkout, first materialize preceding `archive-continuous-pruning-scalable/source-receipt.json` with its `materialize.py`, then run this module's `python materialize.py` and `python generate.py --check --fixture /absolute/path/to/regenerated-source-fixture.blood.native`. Full native runner does not need a predecessor raw receipt.

All four large raw generated files omitted from public distribution, restored by absence-only deterministic gzip mtime0 Base64 ASCII checkpoint, each chunk <512KiB. `python materialize.py` restores exact known files; `--verify-only` checks without writing; mismatched files/symlinks refuse. Exact raw files:
- `source-fixture.blood.native`: 11,558,188 bytes; SHA256 `ddcf81b376629e8eb0b5a37bc4b38a3315f3e2934e7946d00c5328f91264bbf1`.
- `source-receipt.json`: 7,057,083 bytes; SHA256 `c35890da9251bfd124fb30cf6ed1ba7f9045db09db949ca6319aad2d4968050e`.
- `archive_roster.blood`: 955,216 bytes; SHA256 `06aa6aeeb0c1777bed0ec5de00ca0b3c14e0cde033976515a13948afe1300f7f`.
- `archive_ids.blood`: 588,383 bytes; SHA256 `cbcfbe7bd0b25fde05e61ca5302e238849663bae5d1e06f893449ee64ffb700a`.

Run `ENGINE=vm bash run_tests.sh`, `ENGINE=native bash run_tests.sh`, `ENGINE=privacy bash run_tests.sh` with Blood0.0.22 / pinned Clang/LLD19.1.7 native toolchain and offline environment. Use TMPDIR in workspace scratch. Native source-only staging exact shared predecessor digests, own checksum-checked fixture materialization, no external dependencies loaded. VM small genuine source/pin mutation test only, native complete original source (not VM due interpreter cap). See verification.log and reproducibility.json. Earlier source code fingerprints unchanged.

Limits: exact known all-blue original source, archived original custom parameters and supported original single-input v0 ordinary script class only. No claim generic arbitrary production DAG/transaction set, current MLS/PoW/current pruning adoption, current TN10 network state, persistent node or complete independent Kaspa node.

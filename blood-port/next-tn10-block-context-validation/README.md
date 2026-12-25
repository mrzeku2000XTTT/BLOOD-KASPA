# Block contextual mass, script budget, and merge reward review

This bounded native Blood adapter composes prior independent historical indexed UTXO replay with the existing production-direction body-isolation, script-context receipts and coinbase reward accounting. It implements **review only**, not a live block admission or a state commit. The North Star remains an independent Kaspa-compatible Blood node; this package closes a historical integration boundary and reports why the captured current TN10 body is still missing context.

## Actual rooted archival case

`verify_custom691(parent, complete_rows, merged, child)` accepts only the precise known original Custom450 fixture window: selected block row 688, ordered siblings 690/687/689, child 691. All original bodies and headers have independently checked hashes, canonical transaction roots, and exact prior pinned historical identity. The existing `historical-indexed-state-replay.bind_source/accept_child` calls rebuild the selected parent UTXO root from all 1,158 original records and apply all actual source body transactions, including selected coinbase, to reconstruct the child's declared MuHash. They independently verify the original five ordinary public Schnorr witnesses (four accepted-past sources, one child own). No synthetic inputs, keys, signatures or current-network state enter the review. The child own transactions are checked against the derived UTXO view without adding them to that accepted-past state.

The new adapter requires each source and current validated ordinary receipt to match the canonical transaction ordinal, ID and full hash, script shape, exact input references, declared storage mass and input/output value-derived fee. It keeps declared versus actually verified script-unit counters separately. Each supported standard v0 P2PK input has 1 committed sigop, 100,001 script units used and 109,999 allowed. This is the existing scoped standard-script receipt, not a claim of arbitrary script execution. No additional independent block-wide sigop limit exists in the pinned implementation; block limits apply independently to compute, storage and transient mass, with per-input budget enforced by the script engine. The adapter uses exact prior `block-body-validation` totals for complete original bodies and requires contextual recomputed totals to agree, **without** applying the block limit to a whole mergeset sum.

The four known archive sources have the same full direct parents, same work and scores; the current child's four direct parents are exactly those members. The old replay pins the selected and complete ordered source roster. The header's declared blue and DAA increments agree with the fixture's four all-blue, DAA-eligible rows. This is not generic GHOSTDAG or DAA validation. All source fees derive from the successful original transaction receipts. The actual source coinbase payload contributes each source subsidy, script version and miner script; the known complete fixture order drives the existing `account_rewards`. The child payout outputs must exactly equal the derived ordered amounts/scripts/versions; the current miner payload is checked against its own declared blue/DAA score and custom subsidy schedule. Prior original body roots bind actual coinbase bytes. The independent compiled original Rust coinbase method additionally reconstructs the full canonical payload and all payout outputs against the original child.

Archive original normalized parameters are 1 BPS after activation 0 (pre-rate 10), K20, maturity 200, storage mass parameter 10,000, difficulty window32 samples×2, limits 500k compute/storage and 1M transient, PoW skipped. Standard configured Devnet and TN10 are different. The payout accounting module's profile cap is narrowed to the original 64 members and K+1 blues; the archive uses its customized subsidy schedule (1 BPS, 44,000,000,000 sompi at these scores), never the default Devnet 10-BPS subsidy. No live network profile is altered.

| source row | accepted ordinary | fee | compute | transient | storage | verified/allowed units |
|---|---:|---:|---:|---:|---:|---:|
| 688 | 1 | 1 | 2,036 | 1,264 | 0 | 100,001 / 109,999 |
| 690 | 1 | 1 | 2,036 | 1,264 | 23 | 100,001 / 109,999 |
| 687 | 1 | 1 | 1,624 | 1,056 | 1,667 | 100,001 / 109,999 |
| 689 | 1 | 2 | 2,036 | 1,264 | 0 | 100,001 / 109,999 |
| **source total** | 4 | 5 | 7,732 | 4,848 | 1,690 | 400,004 / 439,996 |
| child 691 own only | 1 | 1 | 2,036 | 1,264 | 0 | 100,001 / 109,999 |

Actual child payout values (sompi) `[44000000001,44000000001,44000000001,44000000002]`, sum 176,000,000,005. Actual child root `e43a9b9d0da32c5c445b8b22ff56647b021c179ce2f1b6dff974a3b4fa45a022`, block identity `b221a50c0b328911a37f0b776dcae610db3bf3340922164b74c0e3e390d617a5`. Source order is fixture-bound and verified, not guessed from those amounts. A successful historical receipt **does not** authenticate current TN10 accepted-past context.

## Genuine current TN10 body: unresolved

`wait_current(header, id, body)` uses existing strict body/identity review and exact actual TN10 coinbase payload subsidy/blue score checks. The captured body has seven transactions, 48 input references, declared 48 legacy sigops and zero compute budget, declared script-unit capacity 5,279,952, compute mass 56,700, transient 26,160, storage commitment0, payload subsidy 259,565,436 sompi. It deliberately returns zero verified inputs, no authenticated fee/reward context and `live_admission_allowed:false`. The declaration is not a claim storage commitment or script execution has been verified against current accepted UTXOs. No archive state/metadata is permitted to fill those dependencies.

## Independent evidence and reproduction

`verify.py` requires local pinned Rusty Kaspa v2.3.0 source (commit `2607c4629fe3eddad4e957247c6955358fc96e04`). Verifies source SHA256 for original `body_validation_in_isolation.rs`, `mass/mod.rs`, `mass/units.rs`, `tx.rs`, `coinbase.rs`, `virtual_processor/utxo_validation.rs`. Extracts and compiles the unchanged actual `check_block_mass`, transaction size helpers, `calc_non_contextual_masses`, input commit unit conversion, subsidy manager and full `expected_coinbase_transaction`/`serialize_coinbase_payload` methods in a small typed fixture-only Rust harness. It verifies all six actual body masses, actual archive reward payload/payout outputs, ten subsidy boundaries and 96 pure accounting scenarios with blue, red, both non-DAA rules and zero rewards. The synthetic arithmetic scenarios never return accepted-state authority. It consumes the prior immutable exact root-checked archive checkpoint gzip parts by their recorded SHA256; previous files remain unchanged. No external peers or network access.

```sh
python3 -B verify.py --upstream /path/to/pinned/rusty-kaspa --native
```

Requires Blood 0.0.22, Rust compiler, and native backend already available. Uses a temporary source-only workspace; VM checks original body mass, declarations, current-context refusal and reward arithmetic. Native additionally performs full original root/ordinary validation/reward composition. See verification receipt for measured results. It is not an audited cryptographic package or a live node; current proof/MLS/history/state and generic GHOSTDAG authority remain outstanding.

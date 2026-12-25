# Reusable sampled window state and 320-block archive context

Pinned Rusty Kaspa v2.3.0 commit 2607c4629fe3eddad4e957247c6955358fc96e04;
Blood 0.0.22. New package; previous sources remain unchanged.
Two distinct boundaries: reusable level-0 GHOSTDAG and numeric-window
reconstruction on complete caller-authenticated metadata, and exact
original source header/body/context verification through custom Devnet
archive row320. Neither applies ordinary transactions or establishes an
accepted UTXO or sequence state. No live admission, network, signing,
mining/nonce search, transaction creation, funds movement or public node.

## Reusable window API

Namespace kaspa.archive_windows:

- Rules: difficulty_capacity, difficulty_min, difficulty_interval,
  pmt_capacity, pmt_interval, target_time_ms, max_target_be, k.
  custom_1bps() returns exact custom archive DAA min16/cap32/sample2,
  PMT cap27/sample10, 1000ms, K20, cap2^255−1. Generic bounded capacities
  DAA2..1024, PMT1..1024, rates/time positive <=1e6, K<=1024. Explicit
  parameters; no automatic activation or network-profile discovery.
- Meta: id, bits, timestamp, blue_score, blue_work_be, daa_score.
  Complete supplied root must have zero work/score/DAA. Metadata must
  be authenticated by caller. Generic API does not hash headers,
  check supplied PoW or admit checkpoints with unavailable history.
- reconstruct(r,m,offsets,edges) -> Option<WindowState>: complete
  rooted topologically indexed CSR graph, max512 including root;
  derive actual per-block compact work and recompute GHOSTDAG using
  the shared bit-packed adapter. Check every header score/cumulative
  Uint192 work. Complete consensus order selected first then remaining
  ascending work/hash. Derive eligibility floor (field lowest_daa_score
  means *blue-score* threshold), genesis special, DAA, inherited
  selected-parent sampled caches, sample selected first then descending
  work/hash excluding nonDAA before index increments, and trim exactly
  to highest work/hash capacity. Compare expected bits and PMT strict
  timestamp lower bound. Return sealed window state; frames(), at(),
  rules() get immutable clones. No fabricated parent or history.
- sampled_target(r,m,samples,sp) and sampled_pmt(r,m,samples,sp): pure
  reusable numeric arithmetic on explicit unique ascending work/hash
  sample sets, not their membership. Exact widened integer target:
  remove minimum(timestamp,work,hash), average remaining, measured
  duration at least1ms, expected interval × target time × retained count,
  cap target then compact-encode. Before minimum take selected parent
  bits. PMT fallback selected timestamp when empty, otherwise sorted
  centered up-to11 average with round-half-up. Validate sample sizes,
  ordering, target ranges, metadata and overflow. Generic reconstruct's
  512-rooted bound alone does not establish full-size contemporary
  mainnet windows/history. Explicit caller-provided arithmetic can
  evaluate larger supplied sample windows within cap1024.

## Exact original source context API

Namespace kaspa.archive_context:
reconstruct(seed,source:[SourceBlock]) -> Result<Archive,Error> only
accepts exact configured Devnet bootstrap and chronological original
custom1BPS archive prefix rows1..320. SourceBlock consists of actual
original ID, canonical header preimage and entire body wire. Access
sealed result via at(a,row), rows(a), windows(a).

Each context row returns:

- Original header/body hash links, canonical current header version,
  actual first-parent qualification, complete ancestor antichains at
  every original compressed higher level, original immutable header
  proof digest and level. All original proof digests fail target under
  explicit archive skip-PoW=true: not live/ordinary admission.
- Actual numerical GHOSTDAG/own/cumulative work, DAA/PMT sampled state,
  scores, bits, timestamp, genesis pruning point, actual source IDs.
  This exact original corpus prefix is all-blue; unexpected red rejects
  in archive wrapper. Generic windows separately evaluate red/nonDAA.
- Exact mergeset context hash from selected source timestamp/current
  DAA/current blue score, latest selected-chain ancestor at BS−201
  after cutoff, shortcut ancestor's **declared archived header sequence**,
  prior selected-parent declared sequence, current declared sequence and
  UTXO roots. These declarations are hash-linked original source values,
  **not independently computed accepted-state roots in this package**.
- Original canonical source coinbase and UNVALIDATED ordinary transaction
  witnesses, ordered merge reward basis (source row/hash, blue/DAA-eligible
  flag, actual source subsidy/miner script version/bytes, ordinary source
  transaction count). Check current coinbase version/subnet/lock/gas/mass,
  payload blue score/subsidy, payout scripts/count and value >= actual
  source subsidy. Exact accepted fee total/payout amount is intentionally
  not certified. Authorization and accepted-state integration belongs to
  the separate transaction/coordinator component. No ordinary transaction
  treated as accepted simply because its original body contains it.

## Actual archive findings and handoff

Full original 320-context native prefix contains **109 ordinary source
transaction witnesses** after row211 (none accepted here). First fully
populated DAA window row66, first eviction row67; 368 DAA eviction
occurrences across branch snapshots. PMT first-full row272, first-eviction
row283; 11 PMT eviction occurrences across branch snapshots. Every score,
bits and timestamp context matches independent original metadata/target
oracle. All actual non-genesis members happen to be eligible in this
prefix; synthetic red side-branch test separately verifies nonDAA
exclusion and generic full cache eviction.

Original row214 selected212; ordered blues/eligible [212,211]; blue213,
DAA212, bits504923419, PMT1231006606918. Exact context hash
564ca226d45734d65300eadce5900428e81bece058e16d3af8eacba560f7e7dc;
shortcut row11 declared sequence
b7a1917a92bb3d859b5a9848df1690cbbee3bb8b0347554718be79e7636f2dd9.
Original declared UTXO
147704e523eb3aec34d20df7cb608d7a504bfd6b84287014f905732fa9e9caa8
and declared sequence
48819e63d44cb7ad38e367467fd3d30e8d389b1d28919d4eb77a8fc01e9d4c99.
Contexts for all subsequent sources available in source-receipt.json
frames[row-1], raw original IDs/header/body bytes source_rows[row-1].
No claim of accepted ordinary roster, UTXO root derivation or fully
resolved multi-lane sequence beyond separate coordinator proofs.

## Verification

    python3 generate.py --check
    python3 run_tests.py /path/to/blood vm
    python3 run_tests.py /path/to/blood native

37/37 VM and 38/38 native, no failures/skips/refusals; compiler check
and zero lint findings. Independent Python set-based GHOSTDAG, integer
compact work/target, ancestor sets and sampling/top eviction/central
average, original canonical/protobuf body full hash and ID,
BLAKE2b/BLAKE3 context, libnettle cSHAKE fixed header proof oracle.
Native complete 320 original source contexts plus generic direct
arithmetic/topology/negative controls. VM includes actual 7-header
wrapper, 41-vertex complete real window-state, 12 later original
sampled arithmetic cases, 13 fixed original proof digests, synthetic
red/nonDAA/cache-eviction and invalid rule/metadata cases. Monolithic
large native case deliberately excluded from VM, not claimed to run
there. Runner stages prior sources read-only with byte hashes;
deduplicates exact namespaces and relocates root-only toolchain pin
only in temporary manifests. No external network or private data.

Primary pinned sources: [window](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs),
[difficulty](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/difficulty.rs),
[PMT](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/past_median_time.rs),
[GHOSTDAG](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/ghostdag/protocol.rs),
[sequence/shortcut](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/virtual_processor/processor.rs),
[actual public corpus](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04/testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth).

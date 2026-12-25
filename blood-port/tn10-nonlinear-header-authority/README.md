# Nonlinear genesis-rooted header-context authority

Blood 0.0.22, pinned Rusty Kaspa v2.3.0 commit
2607c4629fe3eddad4e957247c6955358fc96e04. This integrates exact existing
GHOSTDAG/work, sampled DAA and PMT, higher-level parent reconstruction,
fixed declared-target proof, complete ancestry, pruning anchor, merge
depth and finality-point calculations into one bounded header-context
decision. **It is not a current-network historical sync, body admission,
stored block-status change, pruning adoption, or UTXO acceptance.**

## Genuine scope and capabilities

Namespace kaspa.nonlinear_header.

- open_tn10(seed, genesis_proof, independent_genesis_proof_pin,
  input, scenario_clock) requires exact verified-empty configured TN10
  genesis and the opaque reproducibly sealed complete genesis-window
  proof. No passing caller-supplied levels, cache completeness booleans,
  invented metadata or unverified prefix roots. Inputs are canonical
  ordinary header preimages + exact claimed IDs, topologically ordered
  after genesis. Every ordinary current-scope header must pass its own
  real fixed no-skip declared-target PoW, version/clock/parent limits.
  All direct predecessors must occur in the reconstructed graph; unique
  canonical identities and parent antichains enforced. A missing-parent
  error contains exact missing ID and actual measured proof level.
- Each scope reuses the pinned current service's GHOSTDAG/DAA/PMT
  architecture; exact compact work and checked cumulative blue work,
  blue score, ordered blue/red mergeset, selected parent, non-DAA
  threshold, eligible count, highest-work/hash sampled caches and target,
  centered PMT, strict lower timestamp, mergeset size and exact
  reconstructed compressed parent levels are verified from the complete
  supplied graph. No fabricated ancestor status. The scenario clock is
  explicit; it is not a historical timestamp-attestation source.
- Processing pruning point must remain exact configured genesis (no
  source reaches its profile pruning depth). Every parent is rooted in
  this known graph. Derive merge depth and finality point on each selected
  chain by the upstream strict-score depth walk; test each red with
  actual DAG ancestry or a kosherizing blue descended from the merge
  depth root along the selected chain. The first-direct-parent order is
  reported, not silently equated with virtual chain qualification.
- A strict 512-vertex cap (including genesis), 16 KiB per header and
  4 MB aggregate canonical bytes bounds this particular adapter. TN10
  scope applies **current pinned service rules** on a complete early
  genesis-rooted graph only; it cannot reach an ordinary 661-entry
  sampled DAA window or Crescendo historical transition under this cap.
  The preceding linear adapter covers larger current-service direct
  arithmetic, and separate full-capacity numeric tests cover cache
  transitions. None supplies the missing official historical network
  chain. Full current historical proof, adopted processing pruning state,
  ancestor statuses, body/context checks, commitments, pruning import and
  persistent consensus transitions remain separate.
- extend_tn10(previous, seed, proof, new_inputs, clock) binds the same
  actual genesis proof and replays the entire immutable prefix plus new
  input. It does not turn a visible partial suffix into a complete prefix.
  The explicitly supplied new scenario clock participates in the new
  context commitment. No archive-to-current prefix upgrade.
- open_original_archive(seed, verified_archive, full_window_proof,
  independent_expected_proof_pin, input, scenario_clock) requires exact
  original 320-row Custom450 Devnet archive under a separately sealed
  complete-window witness, not any arbitrary skip-PoW source. Rebind
  all original IDs/preimages, already measured immutable original PoW
  digest/level from opaque archive, independently derive full DAA/PMT
  cache histories through target, and regenerate the supplied sealed
  full-window claim including exact prior/local/retained memberships,
  ordered remainder, target, PMT and evictions. Archive has skip-PoW
  explicitly enabled, and each of its 320 actual ordinary supplied
  proofs fails declared target. Archive context is never an ordinary
  no-skip proof or current network status. Source body roots bound by the
  underlying archive constructor do **not** by themselves authenticate
  accepted-past UTXO state or ordinary transaction acceptance.
- Authority and CurrentHeaderContext have explicitly private stored
  fields; all creation helpers explicitly priv fn. summary, at,
  window_at return read-only diagnostic evidence. verify_row requires
  exact expected source/context pin and row ID. current_context issues
  an opaque header-only capability only for a fully checked ordinary
  row in current-service scope with actual no-skip PoW. Not for genesis
  and never for skip-PoW archive. verify_current binds a downstream
  consumer to independently expected source/context and actual ID.
  Historical network status, body-context and live-admission flags are
  always false. No genuine positive ordinary current row available
  (the current capability's successful ordinary branch is unexercised).
- KBNLS001 commits canonical source IDs/preimages; KBNLHA01 commits
  exact scope, source, sealed proof, scenario clock, the complete
  row-by-row expected header context including all reconstructed level
  sets, exact merge/non-DAA/cache rosters, work, target, PMT, DAA,
  pruning/depth/finality, actual proof bytes/levels and selected order.
  Public pins are integrity commitments, not an external trust issuer.
  Root-proof-pin names the configured genesis proof in TN10 scope and
  exact complete-window anchor in archival scope. Invalid attempts
  leave existing immutable authorities untouched.

## Actual results

Independent Python oracle reads original pinned public compressed archive
source, verifies SHA-256 and every canonical BLAKE2b BlockHash, derives
ancestry as sets, independently recomputes work over each complete blue
context with anticone bound (this real source is all-blue), derives exact
ordered eligible/sample memberships using integer retarget arithmetic and
centered PMT, reconstructs higher-parent antichains, verifies measured
fixed proof digest/level from prior independent fixed-proof oracle, and
derives selected-chain depth/finality, source and context commitments.

- 321 authentic archive headers including genesis (291 nonlinear rows,
  188 non-genesis merge-root rows, 117 non-genesis finality-point rows).
  Native full computation verifies every context record against exact
  independent commitment, independently binds both full-window seals.
- At original row 206 (actual 5 direct parents): selected 203, ordered
  mergeset [203,200,199,201,202], DAA 203, bits 505056199, PMT
  1231006606918, DAA 32 / PMT 20, merge root75/finality3.
  PMT is complete **from genesis**, but not yet capacity27; no false
  full-capacity seal for row206. Source proof anchors at rows283 or320.
- Original row283: selected280, mergeset [280,279], DAA280,
  bits504944860, PMT1231006646650, cache32/27, depth153/finality81.
- Original row320: selected316, mergeset [316,318,317], DAA318,
  bits505267398, PMT1231006674770, cache32/27, depth191/finality118.
- Independent source pin
  9b6d57815ca92e55c79f525920c15c869a39b98def9bee2b9f849e0205f8c4cf.
  Context pins row283 proof:
  f87aab92aa0204b405890a58f48026bc9ac00c422a20ee13d463db76ce5c5569;
  row320 proof:
  decaa134af3f26bed8ca2b224f3a1f17068214e5480925e91c8484b89522977c.
- Exact real configured TN10 genesis, source and context pins matched.
  Actual current capture rows0/8/2 independently pass candidate fixed
  declared target, measured levels17/15/15. Each fails missing direct
  predecessor at the first ordinary row in this genuine genesis rooted
  state. Joining two visible current rows does not cure absent earlier
  history. Predetermined single nonce-zero unmined child negative from
  previous fixture fails its real proof. No newly mined or searched
  fixture. No current non-genesis header accepted.
- Pure bounded-merge-depth controls exercise a red allowed by direct
  DAG ancestry, a red allowed only by a kosherizing blue, and a genuine
  violation. These helper drills do not construct headers or authority.
- Scope, source mutation, wrong expected proof/context, clock, bounds,
  and attempted archive-to-current promotion are rejected. Four external
  consumer compiler negatives refuse authority scope mutation, literal
  CurrentHeaderContext construction, private issuer invocation and
  different-package same-namespace token impersonation.

## Verification

    python3 materialize.py
    python3 generate.py --check
    python3 run_tests.py /path/to/blood vm
    python3 run_tests.py /path/to/blood native
    python3 run_tests.py /path/to/blood privacy

Blood VM **6/6** and native **7/7**, compiler check/lint zero findings,
four intentionally invalid cross-package compile attempts refused.
The 320-row actual full archive fixture is native-only; VM executes
actual exact genesis and three actual current proof negatives, pure
merge-depth controls and scope/failure checks. Staging only shares
byte-identical dependency code (manifests are adjusted solely in temporary
test workspace) and prints exact original source hashes. The two larger generated files are stored as deterministic bounded compressed ASCII chunks under checkpoints/; materialize.py reconstructs only their exact pinned bytes, absent-only, refuses mismatches or symlinks, and runs no unpacked code. Native test and generator check automatically restore them on a clean checkout. Source fixture/
receipt generation reproducible byte for byte. No external calls,
live P2P, mining, nonce search, signing, payment, key access or older
source edit. Full Rust binary differential not performed by this package.

Pinned primary sources:
[pre-PoW contextual rules](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/header_processor/pre_pow_validation.rs);
[post-PoW contextual rules](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/header_processor/post_pow_validation.rs);
[depth and kosherizing blue rules](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/block_depth.rs);
[parents builder](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/parents_builder.rs);
[GHOSTDAG protocol](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/ghostdag/protocol.rs);
[window manager](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs);
[primary public archived test source](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04/testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth).

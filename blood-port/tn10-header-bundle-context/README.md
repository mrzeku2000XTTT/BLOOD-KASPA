# Current TN10 canonical public header bundle: measured PoW and partial context

Blood 0.0.22; pinned Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`. New offline header-only partial
context adapter. **No skip-PoW path**. Every included real canonical
header is measured against its declared target. This is not peer
admission, full contextual consensus, or a synced node: the historical
pruning/state/window anchors needed to establish expected targets and
previous admission status are missing, and the API explicitly waits.

## Actual source and commitment

`public-header-bundle.json.gz` is a deterministic **header-only**
projection of the previously authorized local public TN10 capture with
251 original immutable headers. Raw original batch SHA-256
`e04a16f1c021b0aea8b1fb1935755080934c8472da41fb7ec081b44e089b364e`;
projection gzip SHA-256
`6b31af1832280d1e4c849e82da480234a4e8ad06e4b4563e7de1e95b3ea598ac`.
The first five headers and claimed IDs match exactly the preexisting
pinned `live-header-fixtures/fixtures/tn10-getblocks.json` capture
SHA-256 `757bed5d33a83189739caffe524a3e9223c2601f97356f61c1b478ecd9d7f6aa`.
The expanded batch endpoint/time is **not independently established** in
this package; this is a prior public projection, not a fresh source
confirmation. No transaction bodies or private data included; no new
network requests.

`kaspa.tn10_bundle.open_bundle(input: Vec<Input>, expected: [u8],
clock: u64) -> Result<VerifiedBundle,Error>`.
Input is expected known public hash32 plus complete canonical header
hash preimage. `bundle_pin` defines the exact KBTN1001 commitment:
SHA-256 over 8-byte domain, LE64 row count, and each raw hash32, LE64
preimage length, preimage. Full bundle expected pin:
`f6ece4c1bf1b9c121d7390515d771ac7d1215948fc8cb8f5697f0d5f1d60cfa1`.
Expected digest must be obtained independently and authenticated by
caller; an unkeyed SHA digest does not authenticate an issuer or prove
header admission. Exact header descriptor order and bytes committed;
unknown/fabricated expected pin cannot be silently accepted.

## Actual proof, known graph and missing history

- Parse canonical preimage, independently recompute keyed BLAKE2b-256
  BlockHash and require exact public ID. Apply the existing pinned
  TN10 isolation metadata rules without modification (block version2,
  at most16 direct parents, no origin parent, supplied replay clock
  and 132-second future tolerance). Clock is scenario data, not proven
  historical wallclock. Explicit post-Crescendo DAA scope (≥88,657,000),
  non-genesis headers only. Reject unsupported target bounds.
- Invoke existing fixed original-nonce PoW implementation exactly once
  per row and require success against claimed compact bits. Record full
  pre-PoW, PoW and measured block level (max250). Any failed proof
  rejects the bundle; this does not establish expected difficulty from
  the missing genuine DAA window. No nonce generation, modification or
  search. Genesis not inferred from an absent predecessor.
- Reconstruct observed direct parent topology and all pairwise positive
  direct-edge ancestry with packed bitsets. Retain external references
  as explicit stubs, not fabricated rows. No fake genesis root,
  caller-invented historical reachability, or assumed pruned status.
  Known referenced rows must strictly precede child; duplicate hashes
  or references, same-row/forward known references, and actual direct
  parent ancestor pairs visible in the supplied graph are rejected.
- `relation_ids` distinguishes three states. Known direct path (including
  reflexive identity) proves observed ancestry. A safe negative requires
  an inverse observed path or that **every** unseen direct frontier in
  the target's observed past already lies in the proposed source's
  observed past; a hidden target path through those stubs would create
  a cycle. This is conditional on a complete acyclic underlying direct
  graph, not authenticated missing history. Otherwise return
  MissingHistory. No edge from an unauthenticated declared higher-parent
  reference is added to the ancestry relation.

## Conditional higher-level parent reconstruction

`level_at(bundle,row,level)` exposes candidates, original declared
parent set, any resolved derived set and explicit state. It uses
measured proof levels of **actual present** direct parents; at each
level each direct parent contributes itself if its measured level is
high enough, else its canonical declared inherited parent set (or
implicit genesis when omitted). Deduplicate candidate union. Compare
the original candidate header's declared parent set, including its
first omitted implicit genesis level and explicit-genesis termination
rule. Any declared reference not in the possible candidate union
cannot be produced by that parent's supplied lists.

- **LocalReductionMatch**: all proposed candidates are known captured
  headers, remove only positively witnessed strict ancestors, verify
  all remaining candidate pairs' incomparability under the conservative
  direct-ancestry relation, and compare exact sets.
- **InheritedSetMatch**: no direct parent reaches this level and
  every direct parent supplies an identical inherited set, reproducing
  the pinned optimization without requiring unknown comparisons. This
  is conditional on externally established prior parent validity.
- **MissingDirectParent**: cannot derive parent candidate union.
- **MissingRelations**: external/possibly pruned nontrivial candidate
  set or unresolved ancestry comparisons; *do not guess*.
- **StructuralMismatch**: inconsistent declared membership under
  the specified local/previously checked parent-list assumptions.

These are conditional observations about the committed canonical
capture, not authenticated prior status or full exact higher-level
consensus validation. In particular the actual **current processing**
pruning point and origin-child reachability references required by
upstream for pruned blocks are absent. Even the local reductions
do not assert live retention status. Do not reinterpret the candidate
header's declared pruningPoint as authenticated processing context.
No pruned-origin-children substitution is invented. Complete
genesis-rooted archive ancestry is handled separately by the prior
verified profile/parent-level modules.

## Local numerical constraints, exact history wait

`local_numbers` proves local membership only when all direct parents
are present; selects the parent by original declared cumulative
work then raw hash (still conditional on actual predecessor validity).
The entire strict-past difference can be recovered only if each
unknown direct frontier of child is in the selected parent's observed
past, and all local extra candidates are provably not hidden
ancestors of the selected parent by the conservative relation above.
Thus the selected parent plus full difference are known structurally;
otherwise return None. No false merge or historical anticone context.

For those complete local merge sets:
- Derive necessary score/work bounds: selected parent score +1 through
  score +merge count; selected parent Uint192 work plus its own
  compact-derived work through plus all merged own work. For singleton
  merges the two bounds are identical, proving the **relative** blue
  score/work increment conditional on parent's record validity;
  multi-parent bound match does not prove GHOSTDAG coloring.
- Derive local expected DAA increment from selected-parent recorded
  DAA, selected parent first, other true merge members descending
  declared work/hash, skip members below current declared blue score
  minus26,440 threshold, sample every40 (difficulty) or100 (PMT).
  Compare the actual candidate DAA score. As actual current GHOSTDAG
  blue score and predecessor consensus are not fully reconstructed,
  these are explicitly conditional increments and local samples,
  never complete historical windows.
- The previously verified `kaspa.daa_consensus.check_tn10` backend
  receives the actual locally known predecessor/merge records and
  cache_complete=false, and refuses unknown historical cache; it never
  invents an empty fallback. No expected difficulty bits or PMT
  timestamp are claimed for this capture. The archive-header-context
  numeric evaluator applies to complete skip-PoW archive profiles,
  not this normal TN10 partial frontier; no profile extrapolation.
- All `ContextReport` instances retain
  history_wait_required=true, live_admission_allowed=false,
  current_processing_pruning_known=false,
  predecessor_status_authenticated=false,
  historical_wallclock_verified=false. A genuine subsequent complete
  historical state authority is needed. No promotion path in this
  bounded diagnostic.

`context_at` returns row-level proof/context summary, missing direct
hashes, observed unresolved frontier, actual declared pruning
reference, level-state counts, optional local numbers. `context_for`
requires exact original header identity and bytes, never an arbitrary
header matched only by ID. `committed_pin`, `count` and queries are
read-only copies of private verified state.

## Independent evidence (actual original public capture)

**251/251 complete canonical identities and actual declared-target
PoW passes**, measured levels15–21. Independent Python uses standard
BLAKE2b and independently reused libnettle SP800-185 cSHAKE/HeavyHash
fixed nonce oracle, never Blood measurements as expected values.
Python reconstructs direct ancestry as sets, proves conservative
relation, computes candidate reductions and local relative work/DAA
using original archived parent arrays and integer arithmetic.
Exact per-row transcript digest (proof/pre-PoW bytes, measured level,
all state flags/lists and local numerical constraints) and all explicit
higher-level / first-omitted-level candidate-set transcript digest
compared to native Blood. Exact full context digest
`22c20eedbc47412f99dcc83aa893a916a2e55a85f07ff17d9095212a8052e945`;
level digest
`7b67e2fb4af142702551f4804c026ca949489201623316e21530084fc626a39e`.

| Actual observation | Count |
|---|---:|
| Headers with all direct parents present | 247 |
| Rows missing ≥1 direct parent | 4 |
| Missing direct references | 8 (5 unique) |
| Unknown indirect references | 41 unique |
| Total external known IDs including implicit genesis | 42 |
| Exact conditional local merge membership | 243 |
| Exact singleton-relative blue score/work | 141 |
| Matching conditional DAA increments and blue bounds | 243 |
| Higher-level local reductions match | 4,059 |
| Identical inherited higher-level sets match | 10,933 |
| Higher-level checks wait for missing direct parent | 244 |
| Higher-level checks wait for unresolved relations | 75 |
| Structural mismatches | 0 |
| Fully admitted live candidates | **0** |

All 15,311 checked higher levels include canonical explicit lists
and first omitted implicit genesis lists; 14,992 conditional matches,
319 unresolved waits. Original captured local sample occurrences:
nine difficulty (six distinct hashes) and two PMT distinct hashes;
both inherited historical windows still missing. Examples:
- Actual row5 c4032bfc… direct parent row1 8573dfbc…:
  singleton true local merge, exact relative blue score646451196,
  conditional DAA658139602; 17 local and44 inherited level checks match.
- Actual row38 776662ea… two local merge members; DAA658139640,
  actual local40-step sample 4d2b9530…; candidate blue score/work
  lies within exact necessary bounds.
- Actual row198 3cb3c8c1…: two local merge members, DAA658139800;
  same actual sample fad6f017… at difficulty40 and PMT100 phase.
- Actual row250 c4f67f42… singleton parent06527a45…, exact relative
  blue score646451446 and DAA658139852, 16 local and45 inherited
  level checks match; still no authenticated historical window.

VM verifies original one-header full context/level transcript and
original row1→row5 two-header subset for genuine local edge and
relative singleton context. Native additionally replays original six
and full251 header capture. Initial six-header VM hit compiler's hard
64MiB test byte cap; six and full scale deliberately native-only.
No claim of monolithic VM scale performance. Further real fixed
nonce negative test independently changes the very first original
header timestamp by +1ms, reserializes and recommits without changing
nonce, and measures actual invalid PoW. Duplicate/altered identity
and wrong pin rejected, missing frontier remains unknown, wrong
scenario clock rejected. Native test-only internal layer witness
perturbation (not a new valid header or PoW) detects impossible
declared candidate.

## Reproduction and bounds

```sh
python3 generate.py --check
python3 run_tests.py /path/to/blood vm
python3 run_tests.py /path/to/blood native
```

**4/4 VM, 9/9 native**, no failures/skips/refusals in their explicit
lanes; check and lint zero. Blood0.0.22, verified Clang19.1.7 native
x86-64, offline. Generator requires Python and libnettle; it verifies exact source/header projection,
prior first-five capture, original hashes, fixed proofs, independent
context/level transcript, prior oracle source snippet, and ten
byte-identical reused Blood sources; see source-receipt.json.

Explicit local bounds: 512 known headers, 4,096 total referenced
IDs, 16KiB preimage per row and 2MiB aggregate, max251 expanded level
lists and max128 references per higher-level list; pinned TN10 max16
direct parents. Partial current post-Crescendo bundle only; no missing
predecessor guessing, genesis historical reconstruction, full
historical difficulty/PMT, actual consensus status store, current
processing pruning proof, MLS adoption, complete GHOSTDAG coloring,
bounded merge-depth/kosherizing, UTXO/body/ordinary transaction
authorization, state transition, sync, peers or actual chain admission.
No mining, signing, keys, funds or publishing.

Pinned primary sources:
[parent construction and origin-child references](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/parents_builder.rs),
[header isolation, PoW and relation checks](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs),
[pruning and DAA](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/header_processor/pre_pow_validation.rs),
[score/work/PMT/indirect parent checks](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/header_processor/post_pow_validation.rs),
[sampled windows](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs).

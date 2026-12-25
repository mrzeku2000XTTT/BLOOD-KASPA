# Pruning proof apply-stage trusted-history gate

Blood 0.0.22; pinned Rusty Kaspa 2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`. A concrete missing part of
current pruning import, independently checked against actual original
header data: the pruning point's selected-parent chain segment,
sequence-commitment depth and inactivity-shortcut ancestry, all-level
retained reachability and maximal-parent reduction, and the trusted
past/anticone/future and body rules. **No current ordinary pruning
proof, historical state authorization, import, writes, network or
mining.** A configured TN10 local empty genesis is the sole positive
state authority in this package.

## Source rules and limits

- [apply.rs, verify_and_build_chain_segment_map and populate_reachability_and_headers](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/pruning_proof/apply.rs):
  trust-map contains actual trusted bodies/headers plus header-only
  chain tail, not simply every proof header; walk first direct parent
  under the independent chain-qualification invariant; include the
  threshold break block; no unexpected tail block. Construct retained
  union of parents across all levels, descending work/hash maximal
  parent antichain, prefer verified chain mapping parent if present.
  Reject related retained direct parents and trusted future; require
  a body for every trusted block classified in the retained anticone.
- [mod.rs, calculate_pruning_point_anticone_and_trusted_data and score guards](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/pruning_proof/mod.rs):
  source sends a contiguous trusted sub-DAG covering DAA window
  ancestry and a separate seqcommit tail. This package checks the
  supplied retained graph; it does not infer the missing DAA cover
  or grant status for unauthenticated outside ancestors.
- [seq_commit_accessor.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/model/services/seq_commit_accessor.rs):
  within = `low.saturating_add(finality_depth) > high`. The current
  TN10 finality depth is **432,000** at 10 BPS, from
  [bps.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/bps.rs)
  and the exact [params.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/params.rs).
  Distinct original public custom Go Devnet archive F=200, max level
  254, direct cap81, explicit skip-PoW; original archive scope
  must never be used as current TN10 authorization.
- [virtual processor inactivity_shortcut_block_for_pov](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/virtual_processor/processor.rs):
  highest selected ancestor at score <= PP score - F - 1, genesis
  when shallow. This can differ from the PP selected parent's
  seqcommit cutoff: genuine archive point320 has PP score319, SP
  score316, cutoff score116 and shortcut score118. Do not substitute
  one for the other.
- [validate.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/pruning_proof/validate.rs):
  complete proof needs 251 nonempty levels for TN10, actual weighted
  proof geometry, selected tip/last relation to the pruning point,
  cross-level depth anchors and MLS comparison. Local basic shape
  diagnostics rule out supplied incomplete or impossible proofs;
  they do **not** prove full weighted GHOSTDAG, MLS comparison or
  stronger-proof adoption. Current retained graph cap512 and proof
  occurrence cap8192 are bounded diagnostics, not production network
  proof-size limits (pinned M=1000, ordinary non-genesis level needs
  at least 2M blue score). Missing history is a refusal, never relaxed
  network parameters.

## Public API and authority boundaries

`kaspa.pruning_history.begin(profile, point:Raw)` and
`feed(mut Segment, next:Raw)` implement exact canonical linked
selected-chain segment traversal. Canonical hash verified at every
step, exact expected parent ID, no ORIGIN, strict decreasing score and
work, bounded score (<u64::MAX/2) and distinct direct parent checks.
O(1) retained walker state across up to F+2 rows with one rolling
SHA-256 commitment to canonical linked preimages; fixed maximum
16 KiB/header. The point's first parent determines the context score,
and the threshold-break header must be present. A shallow chain must
actually reach the configured genesis. It rejects wrong link, header
hash, invalid score/work relationships and records after completion.
`segment_report` exposes exact required next missing ID, completed
cutoff/shortcut, sequence root and commitment. Canonical ancestry
links alone do **not** prove the first-parent selected qualification
in actual current consensus; report explicitly never claims that
status. The private Segment cannot be externally forged or completed
by field mutation.

`inspect_layout(profile, Request)` takes <=512 exact distinct
canonical header preimages, <=2 MiB total; independent role lists for
proof-row union, trusted members (header-only or actual wire body),
and tail. Total actual body data <=4 MiB. A body is decoded by the
previous native canonical transaction decoder; exact full-hash
Merkle root must equal the header. Body presence here is isolation
evidence, not accepted script/state. Point must occur in proof and
trusted-map roles; having a needed header merely in the proof does
not complete the chain. No unused source rows, duplicate roles,
unexpected completed-chain tail, impossible work edge, invalid
selected override or related retained direct parents. Construct
all-level retained closure in packed row bitsets; omit nonretained
external parent rows, report exact explicit unknown direct/higher
IDs; fallback genesis only if retained. A trusted block in the
observed point future or observed anticone without actual body
prevents structural pass. No observed absence is claimed as global
nonancestry through missing history. `check_apply_layout` is the
strict structural decision: missing complete chain, future, absent
anticone body or missing point body reject. Success is an advisory
bounded apply-stage layout, **not** a proof-import token.

`open_genesis(seed:kaspa.genesis_bootstrap.Bootstrap, expected)`
accepts only the existing genuine configured TN10 immutable bootstrap,
including exact verified local empty UTXO root, canonical genesis
header/body Merkle and known configured pruning point. The immutable
private GenesisState commits exact canonical header/body and local
empty root to independent expected local digest. It does not allow
non-genesis status or authorize arbitrary state. Known exact local
point f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370,
empty root
544eb3142c000f0ad2c76ac41f4222abbababed830eeafee4b6dc56b52d5cac0,
pin
963eeee62c9863004d3dee469d7c4d00fd69c0a6ed216a835f9d5633b186d44d.
Prior genuine complete genesis-window and MLS comparison authorities
remain separate (they too only certify configured genesis).

`inspect_current(genesis, sealed_verified_bundle, Request, proof_levels,
expected_source)` requires actual opaque fixed-target verified
`kaspa.tn10_bundle.VerifiedBundle`, exact independent expected
KBTN1001 source pin, exact source header bytes in order, and measured
actual block proof levels for every captured row. Checks supplied
proof level existence, duplicates, actual level, required level size
and anchoring; cannot pad a cropped ordinary header list into a
genuine higher-level proof. Exact current pruning point absent from
source => MissingPoint without substituting locally configured
genesis or target. Current processing pruning, historical status,
complete DAA/PMT and snapshot sequence/UTXO authentication remain all
false: a fixed-target proof, self-computed pin, trusted-body Merkle,
or partial selected-chain suffix is not a genuine current authority.

The retained layout code is reusable once actual full proof/state
history is available. The chain walker is independent of the smaller
layout cap. A production-sized MLS/reachability implementation,
actual authoritative pruning-point/trusted set and complete window
reachability, full selected-parent and sequence history,
validated relay/PoW/work, authoritative UTXO/SMT state root and atomic
durable import remain distinct prerequisites. No successful current
ordinary state issuer or mutation API.

## Actual evidence and tests

Independent Python generator checks the pinned original official
archive gzip and exact previously measured public header capture,
recomputes canonical keyed BlockHash IDs directly, derives selected
links from original headers (cross-checks original archive first
parents equal highest-work/hash direct parent), rebuilds retained
reachability using mathematical sets (Blood uses bitsets), checks
layout and chain transcripts, and uses exact original/captured
transaction wire bodies. Source files/hashes and every compared
layout row appear in source-receipt.json. The point7 captured body
is the existing exact original public transaction's previously
protoc reconstructed relay response, projected from only its body
fields, not a fresh network packet.

| Actual source scope | Chain rows | PP/SP scores | Cutoff / shortcut score | Native |
|---|---:|---:|---:|---|
| Original Custom450 row320 (explicit skip-PoW) | 72 | 319 / 316 | 116 / 118 | complete bounded layout |
| Original Custom450 row283 (explicit skip-PoW) | 70 | 281 / 279 | 78 / 78 | complete bounded layout |
| Actual TN10 capture rows6–7 | 2 | 646451203 / 646451202 | unavailable | needs original row4 |
| Actual TN10 capture rows0–9 | 5 | 646451203 / 646451202 | unavailable | needs e636c7fc… |

Archive rows 320 and 283 have independently matching retained-layout
digests b788f652044504cc714b0997083060016e1a800ef875ae2c43c2abcf26b23175
and b53561abae6c40dcf5f11685c149d3cca00853a1aafb7adf62a28b7fba99c2f3,
actual body Merkle and strict layout pass. These are **chain
projections of actual skip-PoW source**, not a current valid pruning
proof or imported archive state.

Actual ten-row current fixed-target capture:
- 5 actual local selected-chain rows before missing external direct
  ID e636c7fc088ca09017f5eae9f58394516579315da9b5b17717c1e5eb63efbe83.
- 5 missing unique explicit direct IDs, 41 missing unique explicit
  higher IDs, one observed trusted future and one observed anticone
  with required body absent. Point7 original actual body decodes and
  matches its canonical Merkle root. Actual measured proof passes
  all ten original captured headers. Basic cropped proof rejected,
  as is padding it across all 251 proof levels with point7.
- All 251 existing captured current headers declare the same
  pruning reference
  640d362f902a8e47d751f41114261adf63347495ca829e9324a64de54d7177a5,
  absent from that immutable source. Genuine declared pruning-point
  import readiness refuses even before proof geometry/chain review;
  no identity substitution, no known-state inflation.

Verification: see exact VM/native counts and separate-package privacy
denials in verification logs. Native test includes measured current
fixed proof, actual original archive long cutoff chains and immutable
genesis. No generated valid proof or nonce search; no current peer,
network, keys, status promotion or state writes. All production source
files under 512 KiB. Standalone test staging shares only byte-identical
prior source copies; no original package changes.

Reproducibility (existing verified Blood 0.0.22 and approved staged
Clang/LLD 19 toolchain):
~~~sh
python3 generate.py --check
python3 run_tests.py /path/to/blood vm
python3 run_tests.py /path/to/blood native
python3 run_tests.py /path/to/blood privacy
~~~

# Original staged header-tip and commit-gate diagnostic

**Archive-only, source-complete model; not a real staging database commit.**
The previous phase-oriented preparation checked proof and trusted bytes and
separately modeled source ranges. This module adds the actual original
pruning-point/sink distinction and models ordinary header dependencies,
reachability, sampled contexts, and header-selected-tip (HST) transitions
with a complete independently pinned original Custom450 source.

## Why the distinction matters

Original `apply_pruning_proof` initializes the header-selected tip to the
imported pruning point. `commit_trusted_header` does not update it.
`commit_header` updates it only when `(blue_work, hash)` outranks the
previous tip and the processing pruning point is on that header's selected
chain. The Rust `validate_pruning_points` then separately requires the
processing point to be selected-chain/depth-compatible with (1) the
staging HST and (2) the peer's virtual selected parent (syncer sink), then
verifies the pointed history down to genesis. After those checks, the
IBD flow tests the staging HST timestamp against the original local HST
using **at least 600,000 ms**, not merely >=0, and finally checks the
processing point equals the validated proof point. These gates are not
interchangeable.

The independently generated original JSON oracle and Blood native model
agree on the following for actual original point206 and relay657:

| Complete original-source branch | high655 + 5 antipast | high657 |
|---|---:|---:|
| Ordinary source range + antipast | 448 + 5 | 453 + 0 |
| Complete source seed / modeled trusted metadata | 211 / 77 | 211 / 77 |
| New ordinary modeled headers / existing trusted overlap | 447 / 6 | 447 / 6 |
| HST changes | 321 | 323 |
| Final HST | 657 | 657 |
| Point depth vs HST | 453 | 453 |
| Point depth vs modeled negotiated sink | **448** | 453 |
| Ordered archive-only stage-gate result vs original genesis | **PointVsSyncerSink** | Pass |

**High655 is not a staged-gate pass.** The earlier structural approval of
its source roster and optional 5 antipast entries did not establish the
original separate sink-depth requirement (450). The final HST alone is
insufficient. For high657, the complete source-only model satisfies these
ordered checks against the actual original archive genesis HST (681,115 ms
advance); against the independently selected original cutoff206 HST it
fails the timestamp check (484,894 ms). A wrong pointed history fails before
timestamp checking; a wrong candidate proof point fails after timestamp
checking. The pure timestamp test covers exactly 600,000 ms, 599,999 ms,
backward time and near-u64 limits. These are gate checks under a reconstructed
archive model, not adoption or proof that a real staging import succeeded.

## Independent source and context

`open` checks the original exact 3056-header source and 1200-header authority
file, compares every overlapping canonical input, invokes the previous
all-blue GHOSTDAG/reachability authority, and independently reconstructs
**657 non-genesis DAA/PMT contexts** through actual original row657 from
selected-parent and merge-set metadata. 624 difficulty windows are past
fallback. Actual dynamic cache samples, expected compact target, DAA score,
PMT, and median timestamps are recomputed; exact digest
`d7abc9a846e90c7c660e03c7a1f49e04aa81551fd9eaf41c747deee8a9dd6aaa`
matches `generate.py`'s independent original JSON calculation. The prior
trusted cover is re-derived and pinned. The complete local seed of 211 is
the ancestor union of the seven real original trusted anticone identities;
it includes all 77 metadata rows. **Those 211 source rows are not actual
peer-delivered status entries or historical runtime DB status.** Source
supplementation is necessary; opaque earlier proof/trusted evidence is
not itself sufficient.

`start` takes the actual prior opaque official-order diagnostic state after
its separately verified earlier proof and trusted response groups, plus
this independently complete source. No raw public report can mint the
ledger. `append` checks exact original preimage/id, ordered roster and
parent availability, original pruning-point future relation, expected
numeric-cache membership, and incrementally reconstructs direct-parent
reachability and checks it against original canonical DAG ancestry before
changing the modeled HST. Known trusted entries do not update HST. A wrong
order, missing dependency, changed header or epoch is refused; no writer.
`qualify` binds the original modeled negotiated sink to the prior phase
mode and derives the local original HST from a known prefix <=206, never
substituting a local Testnet-10 genesis or caller-defined HST. It calls the
previous original pointed-history queue on independently derived samples.
All returned result fields are diagnostics; the opaque ledger cannot grant
adoption, status authority, database mutation or live network activity.

**This is not a complete ordinary header processor or real pruned-state
import.** It implements the focused dependency/context/HST/staging guards
with complete archival history, including all-blue selected-parent/GD,
canonical parent ancestry/antichains, DAA and PMT. It does not newly claim
proof-of-work validation (archive skip-PoW), exact live pruned retained-store
higher-level parent reconstruction, real runtime status/cache writes,
ordinary body validity, virtual processing or a full original Rust
header-processor rerun on 447 rows. All current and actual status flags are
false. Prior compiled-original Rust differential separately checked the
true cold post-apply header context and reported zero strict ordinary
passes for actual earlier high320; first new row211 has only 7 of 27 PMT
samples, then missing/invalid-parent cascades. In this module the actual
earlier 115 captured headers are rejected at the existing original
relay-antipast traversal bound (338 > 256), never given the complete local
source seed as if received or accepted. No current proof is fabricated, no
staging commit is attempted, and no current adoption token exists.

## Reproduce

The source/staged manifests pin the entire previously verified phase
machine and current/genesis test dependency graph, the original Rust
methods, and the independent oracle. If no `--input-dir` is supplied, the
prior exact archive generator recreates the required source fixture files.
No external network is needed. Run with Blood0.0.22 and native Clang19.1.7:

```
python3 generate.py
python3 verify.py --blood /path/to/blood --receipt /path/to/receipt.json
```

The harness verifies the exact stage, check/lint, VM pure test, native tests
inside a private network/PID namespace, and three independent compiler
privacy denials. See `VERIFICATION.json` for the exact results and pins.

## Original primary source (Rusty Kaspa 2.3.0, 2607c4629fe3eddad4e957247c6955358fc96e04)

- `consensus/src/processes/pruning_proof/apply.rs`: HST initialize.
- `consensus/src/pipeline/header_processor/processor.rs`: `process_header`, `commit_header`, `commit_trusted_header`.
- `consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs`, `pre_pow_validation.rs`, `post_pow_validation.rs`: validation dependency/context gates.
- `consensus/src/consensus/mod.rs`: `validate_pruning_points`.
- `consensus/src/processes/pruning.rs`: `is_valid_pruning_point`, `pruning_points_on_path_to_syncer_sink`, `are_pruning_points_in_valid_chain`.
- `protocol/flows/src/ibd/flow.rs`: `ibd_with_headers_proof`, `validate_staging_timestamps`.

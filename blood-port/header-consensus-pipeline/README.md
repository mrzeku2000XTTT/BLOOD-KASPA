# Anchored bounded TN10 header pipeline (v0.10)

This is an offline **partial header check**, not full consensus, a trusted
state database, a synced node, or admission to a chain. It composes existing
Blood implementations rather than accepts caller-supplied candidate
blue work, blue score, DAA score, difficulty, mergeset size or median
expectations. It can replay a small *complete local* topological predecessor
DAG rooted at a caller-authenticated common ancestor, subject to explicit
scope and package limits.

## Boundary and APIs

- `Anchor` contains the trusted common ancestor's actual stored identity,
  cumulative work and scores, timestamp, bits, complete inherited difficulty
  and median-time caches, and a `complete` assertion. The assertion is not
  a cryptographic proof. All earlier history is outside this laboratory
  snapshot and must be genuinely common past. The external window records
  must be authenticated by the caller and correctly belong to the anchor's
  past. The API checks dimensions, duplicate IDs, contradictory records
  across caches, collision with local IDs and strictly lower cumulative work
  than the anchor. These necessary guards do not prove completeness.
- `derive_context(candidate,anchor,previous,pruning)` runs a context-only
  diagnostic. It accepts local predecessor **headers**, in topological order,
  not arbitrary supplied edge lists. Actual parent references and actual
  canonical header hashes determine edges. Local predecessors are explicitly
  trusted already-known header records; their identity, work/score, DAA/bits and
  timestamp consistency are checked again, but their PoW and admission
  status are not independently established. The pruning point is a caller
  supplied trusted *current processing context* pointer, not inferred from
  the header's own pruning-point field. It must be a known local predecessor.
- `check_tn10(candidate,claimed_hash,clock_ms,anchor,previous,pruning)` first
  calls the exact canonical header identity and existing real isolation/PoW
  backend using pinned TN10 limits, then calls the context diagnostic.
  There is no skip-PoW path in this composed function. The order is defensive
  (isolation first), not a claim to reproduce upstream first-error order
  across every pipeline stage.
- A `PartialPass` result means only these checked rules passed. Neither
  function returns full acceptance. Isolation errors, available contextual
  rejections and explicit unavailable/malformed-context reports are
  separate outcomes. Missing predecessor data does **not** turn into an
  empty/genesis window. Invalid/scope-exceeding topology never becomes a pass.
- Combined capacity is 128 vertices (anchor + at most 126 previously known
  headers + candidate), at most 16 direct parents each, canonical header
  parser limits, 661 difficulty or 27 PMT records in each external root
  cache. These bounds are local replay limits, not network limits. With
  at most 128 vertices, the 248 mergeset ceiling cannot be reached; the
  comparison is present but not exercisable at its network boundary here.

## Derived pipeline

1. Validate supplied anchor/cache scope, canonical header shape and exact
   parent IDs. Edges must resolve to previously supplied rows. GHOSTDAG's
   checked topological DAG requires a single root, nonempty non-root parents,
   unique hashes and antichain parent sets (duplicates also fail locally).
2. Derive each local block's own level-zero work from compact target using
   the independently verified `kaspa.blockwork` package. Invoke existing
   bounded `kaspa.ghostdag.color_dag` with TN10 **K=124** on that complete
   relative graph. Add anchor's cumulative score and 192-bit work to each
   relative result with overflow checks. This offset construction only
   applies when all omitted history is the anchor's own common past: those
   inherited blues are comparable with every new block, and the constant
   work offset preserves work/hash order. No arbitrary frontier or pruned
   partially missing anticone history is claimed.
3. Verify every predecessor's declared blue score/work against the derived
   values. Build the prior contextual-header package's reachability/selected
   parent snapshot from the derived work and local graph. Cross-check the
   candidate selected parent via its actual work/hash selector and check
   inclusive pruning ancestry from a direct parent. Known predecessors have
   caller-established status; the composed pipeline cannot authenticate
   them or reproduce every invalid/missing status precedence from the node.
4. Starting with trusted root caches, replay every local predecessor and the
   candidate in topological order. Take the actual GHOSTDAG selected parent
   plus computed blues and reds, and derive updated DAA score, expected bits,
   and retained difficulty-window identities using existing
   `kaspa.daa_consensus.check_tn10`. Candidate expectations come from its
   actual computed predecessor context. The prior package's ordinary scope
   guard requires selected-parent/cache records at or above TN10 Crescendo
   activation (88,657,000 DAA); this pipeline will not extrapolate mixed
   historical windows. Root's exact pinned genesis record has a narrowly
   supported direct-child arithmetic special case (empty cache, expected DAA
   zero and genesis bits); subsequent pre-activation descendants refuse.
5. Reconstruct each local PMT cache from its selected parent's complete
   inherited cache: selected parent first, remaining mergeset descending
   cumulative work then raw hash; exclude records below the **current**
   blue-score threshold (max(score−26440,0)); sample every **100** eligible
   DAA increments (10 BPS ×10 seconds); retain highest 27 distinct keys.
   This bounded union implements the cached path of the pinned sampled-window
   manager. Use the existing contextual header package's exact sorted
   centered at most 11 timestamp average (upper central slice for ties,
   integer round), or selected-parent timestamp for empty cache. For direct
   genesis parent the sample cache is empty. Every predecessor's supplied
   declared fields and timestamp must agree; candidate timestamp must
   be strictly beyond derived past median time. Reconstructed window
   records are reused on later rows, not accepted as caller-provided
   per-header expectations.

The result carries computed selected parent, blue score/work, DAA score,
difficulty bits, PMT, mergeset size and actual retained window sizes.
We reuse the contextual module's actual snapshot/selected-parent and PMT
aggregator, rather than fabricate graph links for external root-window
samples: historical cache witnesses are trusted history and are not assigned
invented DAG relations.

## Offline evidence

Fifteen executed test declarations, including five immutable public TN10
archive headers for which the genuine candidate isolation/PoW path succeeds,
but the supplied genesis-only predecessor snapshot lacks actual required
ancestors. All five therefore return explicit missing-context failures,
not full or partial consensus acceptance. Python independently serializes
those archived headers and verifies their public canonical BLAKE2b IDs;
the prior verified block-isolation fixture suite establishes actual proof
levels and deterministic unchanged-nonce negative case.

Synthetic context-only cases prove the direct-genesis arithmetic branch,
current anchored fork selection with a separately generated Python work/hash
and digest witness, inherited-window updating at the full 150-entry DAA
arithmetic threshold, a full 27-sample PMT cache eviction, predecessor
claim mismatches, candidate score/bits/blue work/PMT mismatch, unavailable
anchor/pruning/parent information, duplicate and related parents, mixed
historical records, inconsistent cache overlap and 192-bit overflow. No
synthetic header is represented as a valid PoW or mined block. No nonce
search or other network activity occurred. A full positive real historical
header context is still unavailable because the archive does not contain
its complete authenticated predecessor DAG/window state.

Reproduce with official verified Blood 0.0.22 and native Clang 19.1.7:
```sh
python3 generate.py --check
export TMPDIR=/path/to/private/workspace-temp
bash test.sh
```
The runner stages only source dependency files into a fresh common Blood
workspace. Two earlier standalone packages contain byte-identical public
compact target helpers; the runner verifies equality with `cmp`, then uses
only the PoW package's copy and adds that dependency to the temporary DAA
manifest. Existing package source/manifests remain unchanged. See
VERIFICATION.md and fixture-manifest.json.

## Missing full consensus gates

Authenticated checkpoint/history acquisition, proof/admission of predecessor
headers, independent actual pruning-point derivation, arbitrary pruned
frontiers, pre-/cross-Crescendo state, higher-level GHOSTDAG and indirect
parent derivation, bounded merge depth/finality/kosherizing blues, status and
durable transactional storage, difficulty-cache completeness and root-PMT
cache membership authentication, parent/chain qualification at Toccata,
body/UTXO validation and state commitment remain unavailable in this module.
No full node, synchronization, security or mainnet compatibility claim.
Any production caller must withhold actual acceptance until these rules and
trusted state are established.

## Pinned primary source

Rusty Kaspa v2.3.0, commit `2607c4629fe3eddad4e957247c6955358fc96e04`.
- `consensus/src/pipeline/header_processor/{pre_ghostdag_validation,pre_pow_validation,post_pow_validation}.rs`
- `consensus/src/processes/ghostdag/protocol.rs` (own work, blue score/work)
- `consensus/src/processes/window.rs` (sample iterator, cache and genesis)
- `consensus/src/processes/past_median_time.rs` (actual timestamp aggregation)
- `consensus/core/src/config/{params,bps,constants,genesis}.rs`

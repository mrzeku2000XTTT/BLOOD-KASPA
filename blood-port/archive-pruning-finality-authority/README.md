# Actual original archive pruning history, threshold segment and finality guard

Blood-native V0.10 offline retained-history implementation. This is not a live
Kaspa node and does not admit a network pruning proof, apply a snapshot,
validate all signatures or confer `BlockStatus::is_valid()`. The original
public **Custom450 Devnet archive explicitly sets skip_proof_of_work=true**.
The previous 512-row archive adapter could not reach a real non-genesis
pruning point. This package independently verifies 1,200 original canonical
retained headers, actual complete all-blue GHOSTDAG and pruning histories that
reach three genuine non-genesis points. No newly mined block, key, payment,
network request or imported database.

## Exact reference and profile

Pinned Rusty Kaspa v2.3.0, commit `2607c4629fe3eddad4e957247c6955358fc96e04`.
Original file `testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz`
SHA-256 `b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`.
Original config: 1 BPS, K20, mergeset64, max parents81, P450/F200,
merge depth128, DAA window32/sample2/min16, PMT27/sample10, max block
level254. This module uses only fixed original parameters; not a blockrate
activation or general historical pruning API.

Source correspondence:

- `consensus/src/processes/ghostdag/{protocol.rs,mergeset.rs,ordering.rs}` —
  selected parent max cumulative blue work/hash, ascending unordered
  mergeset minus selected past, K-cluster color rule and work/score.
- `consensus/src/processes/pruning.rs` — `expected_header_pruning_point`,
  `next_pruning_points`, `pruning_points_on_path_to_syncer_sink`,
  `are_pruning_points_in_valid_chain`: precise sample epoch, ordered depth
  and clamp tests, monotone point, pointed history two-stage queue.
- `consensus/src/processes/pruning_proof/apply.rs` —
  `verify_and_build_chain_segment_map` and trusted-header restrictions;
  `consensus/src/model/services/seq_commit_accessor.rs` —
  exact strict `low_score.saturating_add(threshold)>context_score`.
- `consensus/src/processes/block_depth.rs` — `calc_finality_point`,
  `calculate_block_at_depth`; `consensus/src/pipeline/virtual_processor/processor.rs` —
  `virtual_finality_point` clamp and `are_pruning_points_violating_finality`
  double-depth guard. The latter uses known *valid statuses* in a real node;
  this module substitutes independently pinned archive header visibility
  only, so the result is deliberately not actual consensus finality.
- `consensus/src/pipeline/virtual_processor/utxo_validation.rs` —
  verify header pruning point and first-direct-parent selected-chain rule;
  this verifies the first-parent order but not UTXO chain qualification.

Standalone canonical header parser/hash and block-work files are byte-identical
copies from previous `archive-header-context`. No changes to older packages.

## Public API and trust boundary

Namespace `kaspa.archive_pruning`.

1. `open_original(input:[Input]) -> Authority` accepts only exact 32-row or
   1,200-row original committed prefixes. `KBPFAU01` + row count + ordered
   canonical original ID and preimage length/bytes are hashed and compared to
   actual built-in independent SHA-256 source pins before reconstruction.
   Input bound 1,200 rows, 16KiB header and aggregate 4MiB. No arbitrary
   caller-issued expected pin or trusted fields. Each header canonical parse
   and BLAKE2b BlockHash match, actual configured Devnet genesis anchor,
   direct parent antichains and complete retained ancestry, declared higher
   parent sets as known ancestor antichains, positive own work from compact
   bits, checked 192-bit cumulative work. Reconstruct actual selected parent
   and independent all-blue GHOSTDAG: add exact ascending mergeset candidates
   to prior selected parent's entire known blue context; check every affected
   inherited blue anticone count, new candidate K20 cap and merge budget.
   If any red candidate would occur, fail closed, rather than silently accept
   it. Evaluate actual blue score/work and actual DAA recurrence including
   genesis exclusion and old-score exclusion against original header for
   every row. This is an exact **all-blue subset** on complete retained
   canonical header history, not full generic multi-red consensus or exact
   difficulty/PMT/PoW/higher-level proof validation. Separate previously
   verified numeric authority extends only to its own source bounds.
2. Compute sample and expected pruning point independently for every row;
   compare actual original header field before issuing the opaque immutable
   `Authority`. This also enforces first direct parent = selected parent
   throughout this known corpus. `at`, `count`, `source`, `dag_ancestor`,
   `chain_ancestor` are read-only original-coordinate lookups. `next_points`
   rejects inconsistent/global non-sample chains, respects early depth check,
   follows sample links and returns oldest-first requested advancement.
3. `validate_history(authority,synced,sink,history_oldest)` requires a valid
   local sample or genesis at P depth on sink selected chain. Walk the actual
   source chain after candidate, collect newest-first consecutive distinct
   declared pruning references (all validated already), trim later points,
   pop supplied history from newest to oldest, append each referenced point
   to the expected queue, require actual terminal genesis/no leftovers.
   Distinct missing/wrong/unpointed rejection. Result private `History`
   binds unchanged authority pin, exact synced point/sink, history list and
   skipped future point list. Does not reconstruct unknown pruned compact
   state; full retained original prefix is necessary.
4. `validate_segment(authority,history,trusted,header_only)` validates exact
   original-coordinate rosters. Requires separately verified candidate
   header among trusted and selected-parent context present. No duplicates,
   unknown row, wrong candidate/scope. Traverse direct first-parent chain
   from point, verify against reconstructed selected parents; strict seqcommit
   threshold from actual point selected parent's blue score; includes first
   out-of-threshold boundary row (no outgoing map link). Reject omitted
   necessary row or extra header-only row. Restrict trusted rows to candidate
   or known DAG past; no anticone-body authority. `Segment` privately binds
   exact ordered rows, links, source pin and context score. The archive
   demonstrates actual blue score jumps, so never assume parent score =
   point score - 1 when calculating threshold. This is the retained local
   structural segment check, not `apply_proof` or historical body acceptance.
5. `local_view(authority,cutoff,sink,local_point)` explicitly models singleton
   virtual parent set over a known original archive sink (virtual score
   sink+1). Header status is **archived visibility before cutoff**, not the
   source's consensus `is_valid` status. Reconstruct the full retained
   chain depth predicate (strict score below target, clamp to prior point
   when required; genesis and ORIGIN handled explicitly). Compute virtual
   FP with source pruning-point fallback and second-depth FP from that
   block. `finality(authority,view,history)` finds newest supplied point
   visible in original cutoff, tests double-depth selected-chain ancestor,
   rejects absent known point. The source guard can miss reorg violations
   smaller than 2F; this guard is not sufficient proof of compatible
   consensus state. It intentionally does not claim actual global virtual
   state/IBD processing history in archival source. Never promote a partial
   current-mainnet/TN10 bundle based on this predicate.
6. `review(authority,history,segment,view)` binds exact source pin and
   point across opaque inputs, rejects finality guard failure, returns
   private `Review` with ordered history/segment digests and local/syncer
   sink. `summary` always advertises `skip_pow=true`,
   `body_status_authenticated=false`, `live_adoption_allowed=false`.
   `request_network_adoption` always fails `NetworkProofUnavailable`,
   distinct private `NetworkAdoption` type has no successful issuer. No
   stored status or pruning changes actually occur. An actual admitted
   proof (MLS/DAA, independent authoritative local predecessor, real
   status/finality and state import) is a separate gate, not a caller flag.
7. Compiler negative tests in a separate package reject literal forgery of
   `Authority`, literal forgery of `NetworkAdoption`, same-namespace
   cross-package impersonation and direct call of private input-pin-bypassing
   reconstruction. The latter specifically requires explicit `priv fn`;
   ordinary unmarked Blood `fn` is not a sufficient privacy barrier.

## Independent actual source evidence

`generate.py` reads pinned original gzip source, independently calculates
canonical hash bytes using Python keyed BLAKE2b. It enumerates complete
ancestor bitsets and reverse descendant bitsets, tests every retained blue
member's full anticone cardinality (aggregate max 11), computes selected
parent, cumulative work and score directly over full past set rather than
using Blood's incremental counts; independently enumerates explicit
selected chains and epoch samples and verifies every original header's
pruning point. Actual prefix source pins and row digests:

| Rows incl. genesis | Source pin | Full row digest |
|---|---|---|
| 32 | `28221de7ef823deb859f3c5dd203d0a29a2e73454ade85b11e368621ac6ca704` | `dc2053bb586a5af5414140f35f42e91fe5178e2bc95b4084505ea57eb144deb0` |
| 1,200 | `6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25` | `ed6f812ea11c9a6d4c93ea0d6d9ab40b12b2c27e8516e2a8a591d3541003d783` |

Three actual new pruning references, source enumeration rows zero-indexed:

| First changed header row | Header blue score | New point row | Point score |
|---:|---:|---:|---:|
| 657 | 657 | 206 | 204 |
| 855 | 853 | 402 | 402 |
| 1052 | 1052 | 602 | 602 |

At sink 1199, advancement from genesis yields `[206,402,602]`; from 206
`[402,602]`. Three actual pointed histories `[0,206]`, `[0,206,402]`,
`[0,206,402,602]` pass; actual threshold chain segment lengths are 68, 72,
68 including the exact boundary, context scores 199,398,598. Valid earlier
archive views pass the archive-only finality guard. Later known view
cutoff1200, sink1199, local PP602 derives virtual FP1001 and second-depth
FP796; reported history ending at old point206 rejects (not ancestor).
Exact segment links, digest and three histories, actual mismatched/missing
history, wrong or missing segment, unexpected trusted future, mismatched
scope, absence of local known point, stale finality, source mutation and
row substitution tested. No assertion of actual full MLS proof data.

`source-receipt.json` records exact original parameters and all independent
vectors. `source.blood`/`oracle_tests.blood`/`native_full_tests.blood` are
reproducibly generated. Native uses explicit 1,200-row large case; VM uses
small canonical prefix to respect interpreter's configured resource ceiling.

Blood 0.0.22 and private validated Clang/LLD 19.1.7; disabled verdict cache,
offline:

```sh
python generate.py --check
python run_tests.py /path/to/blood vm
python run_tests.py /path/to/blood native
python privacy_tests.py /path/to/blood
```

All checks passed: 2/2 VM and 3/3 native test declarations, zero lint
findings, four intended cross-package compiler refusals. Does not include
actual Rust binary differential or 5,001-row full archival replay. No
runtime network, consensus database import/retention/deletion, full proof
construction or transaction state authorization.

### Prior authority visibility audit

`prior_privacy_audit.py /path/to/blood` independently exercises 11 intended
separate-package compile denials across earlier archive and proof packages.
An externally fabricated old `VerifiedArchive` had compiled before hardening;
that actual escape is now closed in both byte-identical copies. Raw prepared
proof/authority helpers now explicitly private. Full existing suites of eight
prior packages revalidated (76 VM and 93 native declarations, all passed).
See `prior-privacy-verification.log` for package-specific counts and current
source/receipt hashes. This is source-level module privacy, not a general
application-level capability security proof.

### Compressed public native fixture checkpoint

The exact generated native test source is 1,470,432 bytes. For a public
source checkpoint it may be omitted and restored from
`checkpoints/manifest.json` + `checkpoints/native.000.b64` (deterministic gzip
mtime=0/Base64 ASCII, 232KiB). `python materialize.py` verifies chunk and gzip
hashes, bounded output length, exact source SHA256
`145b1d8f71a65a37e0692210cde8f077e9a202bb21a2d8bac00a0da8c36a0f08`,
and publishes only if absent; matching file is preserved, symlink, foreign
or corrupt file refuses. Native runner performs this verification/restoration
automatically; to run generator `--check` on fresh public checkout, materialize
first. Restored exact bytes independently compared to previously passing
1,200-header fixture, no test/algorithm changes.

# Bounded contextual header checks (v0.10)

This module ports part of Rusty Kaspa's ordinary header processing against a **caller-supplied complete bounded snapshot** of known public header statuses, ancestry, stored cumulative blue work and timestamps. Its outputs are partial context checks, never chain admission. It uses the existing canonical header type, bounded reachability checker and selected-parent work/hash comparator; fixture tests additionally reuse the actual level-zero GHOSTDAG coloring implementation.

## APIs and exact scope

- `snapshot(rows, offsets, edges)` accepts unique 32-byte stored block IDs, status values, 24-byte little-endian cumulative blue work, timestamps, and validated topological CSR topology. It rejects duplicate IDs or malformed DAGs. The graph and rows are copied. Local bounds: 512 rows, 4,096 parent edges; only complete supplied snapshots. These are reference-test bounds, not consensus network limits. A row with `Missing` status models an absent status-store entry.
- `validate_parent_relations(header,snapshot)` checks known status on every direct parent. An explicitly invalid parent rejects immediately even after earlier missing parents, otherwise all missing parent hashes are returned in encounter order. HeaderOnly, UtxoValid, UtxoPendingVerification and DisqualifiedFromChain satisfy this *header-status existence check*. It then rejects a direct parent which is a DAG ancestor of another. As the pinned Rust nested loop skips equal hash values, equal direct parent IDs are not rejected by that particular check. Isolation and independent missing/invalid graph state remain separate.
- `selected_parent(header,snapshot)` resolves actual direct parent IDs/membership and uses the existing comparator to select the maximum **supplied stored** Uint192 work and raw hash. This does not independently calculate all stored work or the new block's GHOSTDAG coloring in production. Its test harness supplies work computed by the already implemented GHOSTDAG module over public DAG fixtures.
- `past_median_time(samples,selected_parent_time)` implements the actual sampled-window aggregation, **not a simple median**. Sort u64 timestamps, take the centered frame of at most 11 values (higher of the two possible frames for an even-sized case), then integer-round the mean via (sum + floor(frame_len/2)) / frame_len. Empty window returns the selected parent's timestamp. It bounds samples to 256 and rejects unrepresentable sums; these are local guards. The pinned network's sampled-window size is 27, but exact eligible-window construction and sampling are not implemented here.
- `check_header_subset(header,snapshot,pruning_point,expectations,sample_ids)` performs:
  1. Parent statuses and parent relation checks.
  2. Work/hash selected parent resolution, and inclusive pruning-point ancestry of at least one direct parent (actual DAG queries).
  3. Equality comparisons against **supplied** derived expected DAA score, difficulty bits, GHOSTDAG blue score and big-endian Uint192 cumulative work, in upstream order. The expected DAA/window and new header GHOSTDAG values are **not recomputed** by this routine.
  4. The median-window supplied sample IDs must be distinct known status rows in the candidate's past, then their stored times are averaged as above. Reject header time **less than or equal** to derived median time.
  5. Supplied mergeset size must not exceed the supplied limit; equality permitted.
  
  A `.PartialPass(selected_hash,median_time)` means only those checks against the supplied snapshot/expectations passed. `.UnavailableContext` reports missing or unsupported derived input context rather than inventing a consensus error. `.MalformedHeader` is a local shape/bounds guard using the prior canonical encoder; this API assumes the caller separately ran header isolation. UnexpectedDifficulty preserves actual/expected bits but omits the duplicate header-identity display field.
- `selected_parent_order(header,snapshot,scope)` is **separate** from general header validation. `.HeaderOnly` returns `.NotApplicable`. The caller must establish the applicable Toccata chain-qualification scope before choosing `.ToccataChainQualification`; that mode checks computed selected parent against the first direct parent. This deliberately follows the pinned virtual UTXO source's classification of WrongSelectedParentOrder as a chain-qualification rule, not general header validity. Matching does not imply UTXO/chain qualification.

## Verification evidence

- All six original public GHOSTDAG fixture DAGs from `testing/integration/testdata/dags`: the test harness supplies original topology and exact raw UTF-8/zero-padded hash identifiers, and actual prior Blood GHOSTDAG with equal fixture work unit 1,539,502,703. It uses the computed cumulative work in snapshot rows, then this module's actual reachability/selected-parent check and scope-specific order check. All **84 original non-genesis selected-parent results** match the untouched expected JSON values. No expected selected parent or expected score is provided to the coloring calculation.
- 12 deterministic sampled-time average vectors of size 0 through 27, plus one grouping of five archived TN10 timestamps. Python independently sorts and computes expected results. The archived timestamp grouping gives 1798150211765 ms; **this is a synthetic sample grouping, not a proven network median window**.
- Eight focused declarations check status precedence/missing list, direct-parent antichain and equal-ID semantics, raw-hash tie and high-limb-work comparator behavior, nonapplicability of first-parent order to general header context, inclusive pruning checks, ordered supplied-expectation errors, exact median boundaries, missing/wrong-past/duplicate samples and malformed snapshots.
- 27 distinct declarations execute in each VM, native dev and native release lane. All execute/pass, check and lint clean. See fixture-manifest.json and VERIFICATION.md.

Pinned source paths:
- `consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs` (parent existence/status, ancestor relation), SHA-256 `7a1ca0ec2032d5fd8ed042c30d2ec1bb070a51ba1b918b6d48c68d07083fb767`.
- `consensus/src/pipeline/header_processor/pre_pow_validation.rs` (pruning, expected DAA/difficulty), `eb7fff5ab623244161ccb68ef9b4e3c67d6900c7dc2607e39e39ea667ffc3c04`.
- `consensus/src/pipeline/header_processor/post_pow_validation.rs` (blue data, median, merge limits), `0858b59dd43b1435ee548ee5af97320fca6b8c70b9bde51b9cef49d5b016e970`.
- `consensus/src/processes/past_median_time.rs`, `448e77fc7acc97138191d1e47b1053a6263d45abffe0ea77e2fad8e9a53e0798`.
- `consensus/src/pipeline/virtual_processor/utxo_validation.rs` (selected-order chain scope), `dc018541a13ddf7f06eaae96d6f427eff57d3ab63302cfab3fc5bbbcd8bcd2a0`.
- `consensus/core/src/blockstatus.rs` (status definitions), `2d46d1d123bad0ebaf5c6881f95e778a56ca453e38129651ab30210bb564de73`.

## Reproduce

Use verified official Blood 0.0.22 and isolated Clang 19.1.7. Use a private workspace temp directory with sufficient space.

```sh
python3 generate.py --check
export TMPDIR=/absolute/path/to/private-workspace-temp
bash test.sh
```

The runner stages canonical header, reachability and selected-parent order dependencies plus the test-only GHOSTDAG crate into a common fresh workspace. The source-only copy of standalone reachability omits its local toolchain field because the new temporary workspace pins the compiler. It does not copy dependency tests, install anything or change the original packages.

## Not proven

Full independently derived DAA/difficulty, actual sampled window selection, bounded merge depth/kosherizing blues, expected higher-level parent sets, pruning proof, state/status reliability, full GHOSTDAG recomputation inside the subset check, activation determination, storage transactionality, contextual UTXO verification, and synchronized consensus are not implemented by this module. The snapshot/expectation data are supplied explicitly, never magically trusted or classified as authentic. Keep the check partial and combine with independent state algorithms before any complete validation claim. No live peers, real funds, key material, signing or publishing.

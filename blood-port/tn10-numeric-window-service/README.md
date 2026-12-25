# Current TN10 scalable numeric windows and restored-delivery handoff

Blood 0.0.22, pinned Rusty Kaspa v2.3.0 commit 2607c4629fe3eddad4e957247c6955358fc96e04. **Two deliberately separate lanes:** an actual fixed-proof delivered-header restart evidence handoff that cannot import history, and a conditional full-capacity numeric arithmetic service tested against independent synthetic vectors. Neither lane yields current consensus authority or live admission.

## Exact current rules in bounded scope

Pinned [sampled window manager](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs), [difficulty calculation](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/difficulty.rs), [PMT centered average](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/past_median_time.rs), [network configuration](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/params.rs).

- Current post-Crescendo TN10 full-size 661 DAA sample slots at rate 40, 27 PMT slots at rate 100, maximum 248 eligible/non-eligible mergeset rows with selected parent first and descending work/hash order, blue threshold 26,440. PMT eligibility uses the difficulty full-window threshold, not its own sample count.
- Retain highest (work, raw hash) keys; exclude minimum (timestamp, work, hash) from DAA average; exact integer average then duration weighting then maximum target clamp 2^255−1, compact encoding. Measured duration at least 1; expected duration 100 ms × 40 × 660. PMT uses the centered upper 11 timestamp values, integer half-up rounding; candidate timestamp must be strictly greater than PMT.
- Valid bounded cache requires exact full current roster sizes and strictly sorted supplied valid metadata, matching cross-window duplicate identities and data, no duplicate in new mergeset, selected-parent binding and sensible direct delta bounds. This deliberately excludes activation crossings/short historical caches and never silently uses an empty parent cache or below-minimum fallback for missing current history. Actual configured genesis special empty windows and historical diagnostics remain in previous validated modules.

## Scalable arithmetic

prepare_conditional accepts only full supplied conditional rosters. Its private NumericCache stores decoded DAA targets and an exact wide running sum, avoiding repeated decode/complete cache sort when a new header is evaluated. Each evaluate orders only the new mergeset, derives both sampling sets in one pass, linearly merges sorted old/new top-k lists, updates the aggregate using only retained additions/evicted suffix, scans retained DAA timestamps, and sorts only 27 PMT timestamps. Wide integer arithmetic is sufficient for the pinned Uint320 range; independent test covers targets near the maximum and resulting saturation. Complexity of each cached top-k merge is bounded by 661+27 key comparisons, plus the new mergeset ordering and linear extrema scan. This does not claim O(1) header admission.

snapshot yields a conditional metadata projection and independent content pin; restore_conditional checks the saved pin and reconstructs the wide sum. Even a valid conditional next cache has consensus_authority=false. Altered source, out-of-order/duplicate records, inconsistent overlapping identities, changed selected parent, wrong declared DAA, bits, or timestamp cannot create the next cache.

## Actual delivered header evidence across restart: no fake trust

bind_restarted_delivery combines two opaque prior verified evidence types (frontier Plan and restored window Checkpoint); matches caller-independent expected plan/checkpoint hashes, exact bundle pin, visible row number and actual canonical header ID. Checks actual proof evidence and preserves missing direct/higher/transitive frontier, predecessor status, processing pruning, historical clock, complete DAA and PMT flags. Wrong pin or a header that has not been revealed in this exact plan fails.

Test uses actual public current TN10 header 8fd74661768b785833da64364a6091a2415d3c925c97a544f0c88ee9e0a33860, exact bundle 753232a28ace9f287133fd825d449c321f64505700eab0b2783a379516be65b1, and original persisted fixed proof checkpoint 4bd32ada7afb72d585485212b91c6e747f0de8e85b6d8a5e1bf7c01a3ece3ff6. Re-measures only this fixed header proof from pinned preimage in the test, restores canonical golden evidence, reveals that row in actual prior scheduler. Three direct references are missing; every historical authority flag waits. import_delivered_cache refuses MissingAuthenticatedHistory. Numeric synthetic rosters can never satisfy this handoff. No duplicate full 251-header PoW pass, no network or fabricated trusted current headers.

## Differential evidence and native benchmark

generate.py independently computes ordinary full sorted top-k, target sum, exact compact roundoffs, DAA eligibility, timestamp tie ordering, PMT average, ordered sample IDs and every nested cache-content pin using Python integers. source-receipt.json records all 96 consecutive synthetic full-size steps, including 247 additional mergeset rows at maximum, plus equal-timestamp (duration clamp to 1) and maximum-target cap controls. Tests verify every expected value and subsequent cache pin, with a complete conditional restart/reconstruction at midpoint.

96 consecutive numeric updates verified:
- 93 newly sampled DAA candidates; 73 retained additions and 73 evictions; 37 new PMT samples.
- Zero prior cached targets redecoded during steady updates (initial and midpoint rebuilds are separate). Recomputing every internal DAA target each update would decode 660 × 96 = 63,360; incremental aggregate only adds the retained targets and subtracts evictions. Validation still decodes new input targets, and not a speedup claim for all consensus or node operation.
- Native Blood test timer 229 ms for the 96-step scenario including assertions, per-step content-pin hashing and cache reload. This is an observed arithmetic fixture runtime on this test environment, not network TPS or a Go/Rust speed comparison. No network benchmarking.

Run generate.py then run_tests.py with verified Blood 0.0.22 binary, vm or native (LLVM/clang19 native). Source-only staging reuses prior modules and identical source copies. VM covers actual restored-delivery wait, one complete numerical update, input/authority mismatch controls. Native larger repeated and arithmetic-edge fixtures run separately. The original files remain unchanged.

No mining, nonce searching, network sends, private keys, signing, transactions, actual funds, publication or prior module edits.

Final verification: Blood check and lint (zero findings) pass in both lanes; VM 5/5 and native 8/8. Generated oracle tests and source receipt reproduce byte-for-byte.

Authority hardening follow-up: Blood bare function names are externally callable unless explicitly private. All production internal helpers are now explicitly private; no public functional API or canonical fixture bytes changed. The privacy test lane verifies direct external access to internal helper(s) and opaque capability construction is refused (for modules that expose an opaque capability). Reproduce with run_tests.py and privacy.

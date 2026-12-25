# TN10 authenticated-window bootstrap boundary (Blood 0.0.22)

**Scope:** immutable public read-only diagnostics, not synchronization or consensus admission. This module uses the real 251-header current Testnet-10 capture and previously verified fixed declared-target PoW bundle. It reconstructs the *observed* selected-parent suffix of each header, independently distinguishes missing past from complete local mergeset coverage, and refuses to fabricate DAA or PMT history.

## Pinned rules and source

Rusty Kaspa v2.3.0, commit 2607c4629fe3eddad4e957247c6955358fc96e04:
- [Sampled window manager](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs): selected parent first, descending work/hash remaining mergeset, exclude non-DAA blue scores, sample using incremented selected-parent DAA; bounded heap inherits selected-parent cache. Genesis is a special empty-window case, whereas origin with insufficient history errors.
- [Network params](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/params.rs): current 10 BPS sampled DAA capacity 661/rate 40/minimum 150; PMT capacity 27/rate 100; blue-score threshold 26,440.
- Existing Blood-native modules: tn10-header-bundle-context (opaque fixed-proof checking), genesis-bootstrap (immutable exact configured genesis seed), pruning-proof-authentication (offline MLS comparison/audit). The current package does not change those sources. The staging script removes byte-identical duplicated namespace files and adapts only staged manifests.

## APIs

- diagnose: bounded metadata-only reports. Independently reconstructs known transitive direct ancestry and tests whether missing frontiers are common to the candidate and selected-parent past. Only then does it derive a conditional exact strict mergeset and sampled DAA increment. At every unresolved context the suffix starts at a new unknown-history anchor (not a genesis or empty real cache). Input scope is at most 512 current TN10 rows with at most 16 direct parents per row, no direct genesis jump, and monotonic supplied direct parent metadata; outside this bounded observed scope fail closed.
- from_verified_bundle: binds the exact ordered canonical header preimages to the existing opaque VerifiedBundle pin and checks each independently derived local mergeset/sample roster against its original local-numeric witness. No duplicate full PoW pass. The fixed-proof-evidence flag is distinct from historical validation; all historical/admission flags remain false.
- For each conditional selected-parent suffix, accumulate bounded highest-work/hash DAA and PMT sample lists. Counts of samples with at least the anchor's declared work are a conditional lower bound on membership surviving unknown earlier strict-past samples (which must have lower work if all consensus metadata is valid). Deficits are capacity/minimum gaps from this lower bound, **not an exact number of missing blocks or proof of membership**.
- genesis_witness: verifies the actual configured TN10 immutable genesis bootstrap and its exact empty special windows, but refuses current-capture attachment. Other network genesis seeds are rejected.
- pruning_dependency: accepts a typed pruning authentication/comparison receipt solely as supplied comparison evidence. Such a receipt does not establish an adopted current processing pruning point or full PMT/DAA cache membership. It never permits import.
- No function returns expected bits, PMT, trusted state, or live admission. A pin checks content equality, not remote issuer or consensus trust.

## What the actual capture demonstrates

Independent Python canonical BlockHash and bundle-pin recomputation, graph-set reconstruction, and exact per-row selection cross-check against prior 251 real fixed-PoW receipts. Full native digest: 5725ece52e8e6cc6dc399bfe687ad5603ea8ba6cce914420dfc2e6ac02955919. Exact immutable source bundle pin: f6ece4c1bf1b9c121d7390515d771ac7d1215948fc8cb8f5697f0d5f1d60cfa1.

- 251 headers; 243 locally complete conditional mergeset contexts; 8 missing-history suffix anchors.
- Longest contiguous conditional selected-parent suffix: 163 links.
- Largest observed (and conditionally guaranteed-newer) DAA roster: **6** of 661, deficit at least 655 to capacity; 144 more to the minimum calculation count.
- Largest PMT roster: **2** of 27, deficit at least 25.
- Five unique missing direct external hashes, listed in source-receipt.json; no actual configured genesis direct edge; one declared pruning-point hash, not authenticated processing state.
- Last row's suffix anchor is captured row 11 (zero-based). DAA sample rows 237, 197, 157, 117, 77, 37; PMT rows 197, 97. All 251 exact partial windows, anchors, per-row local samples, frontier IDs and capacity deficits are recorded in source-receipt.json.

The reference may reuse a complete authenticated predecessor cache; it must not silently use parent bits because incomplete captured samples happen to be below 150. To progress, obtain genuine header/verified predecessor history, selected-parent and eligible mergeset/GHOSTDAG context, complete DAA and PMT cache or sufficient measured ancestry, and actual adopted processing pruning/retention authority. Header proof of declared target, known genesis, and a sealed comparison are individually insufficient.

## Reproduction

Run generate.py with Python 3 in this directory (uses existing sibling immutable public projection and prior proof receipt; no PoW generation). Run run_tests.py using the verified Blood 0.0.22 binary and vm or native. Native uses LLVM/clang 19. The VM lane includes the actual small metadata fixtures, an opaque actual one-header fixed proof, synthetic incomplete-history and topology/DAA controls, and actual TN10 genesis. Native-only large cases compare the entire 251-row diagnostic against the independent oracle, rebind the actual selected-parent pair and prove the precise local extension, and use the full pinned 251-level canonical genesis MLS comparison receipt to check that it cannot import current windows.

No nonce search, live node, P2P traffic, private keys, signing, transactions, mining, source publishing or funds.

Verified final results: Blood check passed; lint zero findings; VM 9/9; native 12/12. Independent generated fixtures reproduce byte-for-byte on a second generation.

Authority hardening follow-up: Blood bare function names are externally callable unless explicitly private. All production internal helpers are now explicitly private; no public functional API or canonical fixture bytes changed. The privacy test lane verifies direct external access to internal helper(s) and opaque capability construction is refused (for modules that expose an opaque capability). Reproduce with run_tests.py and privacy.

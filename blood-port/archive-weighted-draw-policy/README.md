# Native bounded weighted policy, controlled draw transcript

Independent read-only diagnostic of pinned Rusty Kaspa v2.3.0 weighted selector arithmetic with **caller-supplied deterministic 53-bit uniform draw fractions**. Not a production RNG, RNG seed replay, active selection service, mining job, header/block construction, nonce search, signing, current admission, public peers or forwarding. Uses previous actual six verified genuinely signed archive candidates, and clearly distinct synthetic numeric controls. All outputs are IDs, counters and arithmetic evidence only, no transaction or block body.

## Scope and pinned source semantics

Pinned mining/src/mempool/model/frontier/{feerate_key,search_tree,selectors}.rs and frontier.rs. The reference SearchTree uses 64-key leaves, sorted ascending by cached positive finite f64 fee/mass cubed, absolute fee, ID. This bounded native implementation restricts **≤64 keys, a single leaf**, no general B+tree multi-level floating reduction/rounding or complexity parity. Source-equivalent positive finite weight formula; zero/invalid weights, zero fee, mass beyond limit, duplicate IDs, empty/over-limit leaf and invalid gas bounds explicitly reject. No signed zero-fee archive claim. Strict prefix interval comparison query < cumulative sum, last-item floating clamp, sum recomputed after removal rather than subtracting extreme weights. Independent Python oracle deliberately uses left-fold IEEE-754 additions (Python 3.12 compensated builtin sum is not Rust f64 Iterator::sum); actual tests compare exact 64-bit floating total and query representations on every controlled draw, not only chosen ID.

A supplied integer d in [0,2^53) maps exactly to uniform fraction d/2^53 then times current weight range. MutatingTree Rust Standard f64 distribution feeds such fractions. In-place Uniform is represented by caller-provided normalized fractions, not a claim of Rust rand's internal seed-to-uniform mapping, scale adjustment or generated traffic. Tape bounds4096; out-of-range fraction and exhausted tape safely refuse without committing new review state. Draw consumption reported, unused tape permitted. Prior reference f64 tie-order controls remain unchanged.

- **weighted_archive / weighted_control:** sealed archive-only frontier issued solely from previous authenticated ArchivePriority, synthetic controls explicitly different scope. Private constructor cannot mint archive authority. No provisional unconfirmed inputs.
- **weighted_probe:** exact one-leaf controlled interval choice, total/query bits.
- **MutatingTree specialization:** take weighted point against current sorted active keys, remove selected/skipped key, defer mass failures, after eight mass null attempts stop round, restore deferred candidates next round **only** if fit new gap, permanently drop lane/gas skips (matching explicit pinned reference compromise). Preserve accepted resource counters and release rejected current-round selected mass, lane occupancy and gas exactly. Refuse duplicate/unknown selection rejection. Report selected IDs, actual consumed draws, detailed per-draw states, remaining/deferred counts, strict reference success thresholds. No active job.
- **In-place bounded sample:** sorted full key range, collision cache and inclusive uncached-top prefix narrowing, sample mass target floor1.2× budget, greedy-gap target floor5%, eight null attempts. Freeze occupied lanes on first attempted new lane beyond cap and complete by descending best uncached eligible key (equivalent one-leaf global merge of per-lane heaps). No greedily enforcing gas until previous verified SequenceSelector with explicit supplied sample order. Distinguish collision/narrowed/frozen-spill events and deterministic frozen completion. No PRNG invoked.

## Actual public archive witnesses

Original row688 complete authenticated 1,158 UTXO root, prior native verified sources 710,689,699,687,690,688 (fee1/2 and normalized mass1667/2036). Native rechecks all six original public signed inputs through actual prior opaque Bound/FullState and sealed pool, not synthetic invented transactions.

- Mutating branch budget4000: tape selects source688 and687 at mass3703, four deferred; explicit rejection releases source688's 2036 mass; next controlled tape reconsiders fitting candidates, selects source710, retains prior accepted source687. No actual consensus rejection or job implied.
- In-place branch budget2800: explicit supplied draw fractions yield 710,689,688,699,687,690 with four collisions, 10 draws; inclusive prefixes and every f64 query/total bit verified. Previous exact SequenceSelector consumes sample IDs and selects source710 first under the controlled budget.
- Actual roots, order, fee/mass independently preserved from previous verified priority oracle. No historical observed mempool traffic claim.

Independent synthetic controls: extreme weight removal recomputes tiny surviving total rather than zero-subtraction; exact equal-weight boundary d=2^52 chooses second item by strict comparison; eight mass null attempts with deferred behavior; lane and gas permanent skip after rejection; in-place lane freeze completion, eight null attempts and repeated top collision narrowing. Invalid draw d=2^53, missing tape, duplicate ID, zero fee, zero mass, 65 keys rejected. These numeric controls are not real signed lane transactions.

## Reproduce

Blood 0.0.22, LLVM/Clang19 native, Linux user/network/PID namespace, Python3, prior exact public source corpus:

    python3 blood-port/cli-replay/fetch_public_corpus.py
    TMPDIR=/path/to/isolated/workspace blood-port/archive-weighted-draw-policy/test.sh

Exact previous footprint and source manifests, actual bounded native archive fixture, no full5000 replay, no previous package modifications, no external sockets or native executable shipped. Source oracle includes all exact ordered traces and bit-level arithmetic, limitations explicit.

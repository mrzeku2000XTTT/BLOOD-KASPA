# Native original archive candidate priority and bounded post-sample sequence policy

New distinct read-only selector diagnostics. Prior archive-mempool-template-selection covered equal-fee/equal-mass three-candidate TakeAll; this adds **genuine unequal priorities**, real descendant authorization boundary, and independent deterministic **post-sampling** SequenceSelector resource/rejection behavior. No header/block construction, active mining job, timestamp, nonce search, broadcast, current state, unconfirmed current admission, signing, keys or funds.

## Pinned selector contracts

Rusty Kaspa v2.3.0 mining/src/mempool/model/frontier.rs, frontier/feerate_key.rs, frontier/selectors.rs, transactions_pool.rs, check_transaction_standard/limits and replacement policy; exact hashes in priority-oracle.json.

- **build_archive_priority:** accepts actual opaque prior archive Bound, complete authenticated FullState and actual sealed Pool only, exact root/row/ID match. Each ready candidate revalidates original witness signature, maturity, amount, input availability, storage/non-contextual mass and policy at the selected root. Its input must not depend on any unconfirmed pool-ready producer. Report exact fee, gas, three masses and normalized rank; no transaction body, header or template.
- **reference_weight_order:** positive finite reference-style f64 fee/mass cube, higher absolute fee, raw ID. Previous exact wide rational rank remains unchanged; new comparator distinguishes tested floating-point rounding ties. In control fee_a=1,000,000,000,000,000,001 /1000 vs fee_b=2,000,000,000,000,000,000 /2000, exact rational A higher, both f64 rates round equal and absolute fee B higher. Equal ratios also prefer larger fee and identical weight/fee prefer greater raw ID. Independent arithmetic oracle, not full bit-for-bit libm/Rust powi parity for every possible f64 input. Actual tested ranks are well separated and equal ties deterministic.
- Actual reference branch choice diagnostic: total<=budget TakeAll; total>4*budget Sequence; remaining MutatingTree. The actual randomized sampler (both in-place and mutating weighted tree) is **not implemented or invoked**. No active miner candidate or block creation. start_archive_sequence only accepts an opaque verified archive frontier and explicit sampled-order ID list constrained to that frontier. Synthetic sequence controls are separately typed Control and cannot acquire archive authority.
- **sequence_next, sequence_reject, sequence_report:** original post-sampling SequenceSelector semantics with bounded deterministic supplied order, mass (<=500k), lane count (<=50), gas (<=1e9), keep scanning small items after non-fit, preserve accepted mass/lane counters across rounds, never reselect prior selected entries even if later rejected, release exactly rejected mass/lane/gas, reject an already-rejected or unknown/current-round-missing ID explicitly rather than panic. Reference success criterion no rejection OR strict >80% mass utilization OR strict <20% rejection fraction. Safe local bounds, no live mining.
- Pure independent synthetic sequences exercise mass skip/fill, lane/gas caps and release on rejection, accepted resource retention across rounds, duplicate/rejected IDs, invalid budget and exact 80%/20% strict threshold. These are numeric policy controls, not signed transactions or a fake actual lane corpus.

## Genuine public signed archive data

Independently recompute original public Custom450 row688 root 1,158 UTXOs (DAA686) and verify original signed inputs available at that actual earlier root, not just all transactions' own later roots. Native prior UTXO full authority checks actual signatures/fees/masses at that root.

| Source row | Actual rooted fee | Compute | Storage | Normalized priority |
|---:|---:|---:|---:|---:|
|687|1|1624|1667|1667|
|688|1|2036|0|2036|
|689|2|2036|0|2036|
|690|1|2036|23|2036|
|699|2|2036|0|2036|
|710|2|2036|0|2036|

All six independent public original signatures verify on this exact root, no overlapping inputs. Reference best-first ordering 710,689,699,687,690,688, total normalized mass11,847; actual prior rational order agrees on these concrete candidates. Later source1984 signed candidate and actual descendant source694 remain missing-input orphan candidates at this earlier root; they never enter frontier. Actual source691 input available but immature (686−488=198 <200). Strict relay policy rejects each genuine fee1/2 against actual non-contextual compute fee floor (storage-only mass doesn't inflate the relay minimum). Separate actual bounded local pools verify count, canonical-byte and orphan capacity reject without losing existing entries; hard-bound refusal rather than general reference eviction/replacement parity.

Actual genuine source694 spends source689 output index1. Native earlier root before parent in local ready set stores exact missing-input orphan. Once parent source689 is only ready, exact same descendant refuses provisional/unconfirmed DAA context; no mempool-produced output is treated as accepted UTXO. Original independently verified actual child691 selected-source proof accepts source688,690,687,689 and commits original accepted-past root. Register four accepted IDs; source689 now refused as already accepted. The same original signed source694 promoted only after actual new rooted UTXO availability/signature validation, fee2, mass2036; prior orphan remains unchanged. No claims of observed historical mempool traffic or full unconfirmed ancestor/descendant admission.

A deterministic explicit priority-ordered diagnostic sample from genuine six witnesses runs native SequenceSelector controls at mass2800: each selection/rejection releases exactly resources; unsupported lanes need synthetic cases. Test branch classification for genuine frontier/budgets500000,4000,2800. Independent source and all exact rounds in priority-oracle.json.

## Reproduce

Blood 0.0.22 native LLVM/Clang19, Linux isolated net/PID, Python3, prior exact public source fixtures:

    python3 blood-port/cli-replay/fetch_public_corpus.py
    TMPDIR=/path/to/isolated/workspace blood-port/archive-mempool-priority-sequence/test.sh

Pinned prior archived stage and complete source root materializers. No previous package edited, no public network or native binary shipped. Native actual test reuses one actual root seed and exact child proof, no expensive full5000 replay.

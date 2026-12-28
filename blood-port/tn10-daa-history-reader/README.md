# TN10 historical DAA reader

This package is the versioned reader for sample selection and timestamp estimation. It does not replace `tn10-daa-rpc-successor`, and it does not edit that package, its receipts, or the canonical RPC pins.

The selection rule is `get_chain_block_samples` in `consensus/src/consensus/mod.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`. Pruning-point compact headers come first, from genesis through the latest pruning point. The selected-chain samples then start after the index of that latest pruning point. The step is `max((tip_index - low_index) / 3, 1)`. The pinned range is `(low_index + step)..=high_index`, then the sink, with duplicate indexes removed. The sink is included only when that checked addition fits in `u64`. `chain_sample_indexes(18446744073709551615, 18446744073709551615)` has step 1, and `18446744073709551615 + 1` is not representable, so the result is `IndexStepUnrepresentable`. It does not return an empty list and does not claim the sink. A descending index pair is an empty list. TN10 does not insert the mainnet 16-point table. That table begins at timestamp `1636298787842` and is not a TN10 source.

The estimate rule is `get_daa_score_timestamp_estimate_call` in `rpc/service/src/service.rs` at the same pin. Samples are walked from the newest score. The first sample whose score is less than or equal to the query is the right-most such sample. Equal adjacent scores are accepted. Only a decrease is `UnorderedSamples`. A query at or beyond the newest sample adds `(score - sample_score) * target_time_per_block`, with the product and the sum held at the u64 ceiling. An older query uses the fraction of the DAA span between that sample and the next newer sample, multiplied by the timestamp gap, then truncated. A timestamp that moves backward contributes a zero gap. Samples `(0, 1000), (10, 2000), (10, 2000)` give query 5 the timestamp 1500 and query 10 the timestamp 2000. Samples `(0, 1000), (10, 2000), (10, 2500), (30, 4000)` give query 10 the timestamp 2500, the right-most equal score, not 2000.

`tn10_authenticated_history` returns `MissingPruningHeaders`. The authenticated inputs are absent:

- Pruning-point compact headers for TN10, ordered as `(hash, daa_score, timestamp)` from genesis through the latest pruning point. `tn10-daa-rpc-successor` has only the genesis sample `(0, 1633687894966)` and TN10 target `100` ms.
- The selected-chain index of that latest pruning-point hash, the tip index, and the compact header `(daa_score, timestamp)` at each index from `chain_sample_indexes`.
- `tn10-window-history-bootstrap` records a conditional observed suffix and states that it has no complete historical DAA series. Those headers are not the pruning-point series.
- `archive-dynamic-joint-rpc` is not the TN10 selected chain.

The functions `chain_sample_indexes` and `estimate_one` are ready for those vectors. The tests use synthetic scores only. A lone genesis sample follows the multiply path. That result is not historical TN10 interpolation. Both adoption gates stay false.

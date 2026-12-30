# Original UTXO effect record arithmetic — source-only successor

North Star: an independent Blood-native implementation of Rusty Kaspa v2.3.0, pinned to original commit `2607c4629fe3eddad4e957247c6955358fc96e04`.

This packet does not replace any existing canonical files. It contains two independently source-reviewed additive arithmetic/content codecs and the exact leaf-package selection. Its selection is a **prospective** source map (12 rows / 5 packages), not a materialized workspace or a test result. No compiler, lint, runtime, peer, database, wallet, or current-state operation has been run. No genuine accepted-task or current-admission authority is issued.

## Two separate original effects

- `utxo-diff-value/block_utxo_effect_rows.blood` projects the bounded current UtxoDiff row (versioned 0x19 scope) and normalized Uint3072 UtxoMultisets row (0x1a) from existing immutable Committed states plus a net diff. It verifies applied typed state, normalized residue and expected header commitment. Original HashMap serialization order is not specified; ordered original reads roundtrip and compare semantic canonical content. Caller inputs remain content only, never an acceptance permit.
- `commitment/original_virtual_raw.blood` projects the raw (non-normalized) 384-byte numerator and 384-byte denominator of the original VirtualState multiset from a normalized selected-parent stored multiset, selected-parent coinbase effect, and actual ordered per-source transaction-level effects. The original selected-parent coinbase is separate; the original per-transaction factors are grouped and combined with the existing MuHash arithmetic. Canonical factor inputs permit grouping-independent field arithmetic. The rare noncanonical raw element case is refused because upstream raw identity short-circuit and parallel grouping can affect the exact raw representation. Net diff cancellation cannot reconstruct these bytes. The helper confirms actual complete resulting typed content and normalized residue; none of its arithmetic inputs are proof of accepted source membership.

## Required integration gates

A future real validated-task owner must derive the effects from the authenticated selected parent and consensus-ordered mergeset with actual typed source bodies, input availability, full original script/sequence/coinbase/pruning/commitment/own-body checks, physical old-row lease and genuine same-generation original status. A public row projection or a caller-provided order is insufficient.

Block-chain UTXO validation must commit the original diff, normalized residue, ordered acceptance data, pruning sample and SMT effects with UTXOValid status in the same generation. Virtual state calculation is a separate original batch: actual old-virtual-to-new-virtual accumulated physical UTXO diff, new current VirtualState record (including selected-parent-to-virtual diff and the raw two-field multiset), exact selected-chain removals/additions/highest index. Existing original row-format sources are pinned separately; the existing VirtualState parser's bounded prefix splice is **not** applied by this packet. No duplicate physical store or new state authority exists.

Source-review scope only. Actual original populated transaction source groups and exact raw reference serialization, Blood compiler/lint/native tests and the integrated genuine owner are unverified. The real public synchronization milestone remains unproven.

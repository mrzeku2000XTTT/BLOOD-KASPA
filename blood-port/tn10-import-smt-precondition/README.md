# TN10 import and SMT export preconditions

Assignment BK-GROK-001. Base `68d213ae6f1c780d26efb8f4d1a7eb0dafa077e0`.

This package reviews two early returns in pinned Rusty Kaspa `2607c4629fe3eddad4e957247c6955358fc96e04` and the IBD stability order around them. It is a pure function over caller-supplied identities. Current adoption stays false.

## Pinned source

| File | Length | SHA-256 |
|---|---:|---|
| `consensus/src/pipeline/virtual_processor/processor.rs` | 81050 | `dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb` |
| `protocol/flows/src/ibd/flow.rs` | 54603 | `c04e5ea78cb883f2b0b17ed9edf21a412efca6d161dfade41b7023001d0e7fc7` |

`import_pruning_point_utxo_set` (processor.rs 1518) returns `PruningImportError::UnexpectedPruningPoint` when `new_pruning_point` differs from the consensus pruning point (1525-1526). It then unwraps `headers_store.get_header` (1528). It returns `PruningImportError::ImportedMultisetHashMismatch` when `imported_utxo_multiset.finalize()` differs from `header.utxo_commitment` (1530-1534). This review stops there. The later utxoset position write, UTXO copy, point-transaction validation, and virtual commit stay out of this package.

`get_pruning_point_smt_metadata` (processor.rs 715) returns `ConsensusError::UnexpectedPruningPoint` when the local pruning point differs from the expected point (724). When that point is genesis it returns `cannot export SMT metadata: pruning point is genesis` (727-728). After the metadata row is present it unwraps the point header (736) and that header's first direct parent (737-738). A missing parent stops the export before the root compare.

`IbdFlow::ibd` keeps `is_utxo_stable => is_smt_stable` (flow.rs 136) by downloading SMT before UTXO (144 then 155). The headers-proof path and the pruning-catchup path use the same order (186-187 and 202-203). `sync_new_smt_state` (720) unwraps the pruning-point header (725) before the SMT request. `sync_new_utxo_set` clears the old set (820) and calls `async_set_pruning_utxoset_stable` (823) only after `import_pruning_point_utxo_set` returns (914). A stable UTXO flag with a refused import preflight is `UtxoStableBeforeImport`.

The published compact p402 to p602 pair stays the pinned insufficient result: level 1, common row 370, defender total 148195658, challenger total 129029734. Receipt `blood-port/pruning-proof-rust-reference-differential/VERIFICATION.json` SHA-256 `ce4d021676f7f8e19320abb371270ea5025737f78009b927baaac12232856995`. This package does not recompute MLS. Other totals, including the full genesis-rooted pair and the reverse compact pair, stay `CompactNotPinned`.

## Public capture

Configured genesis `f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370` is the local consensus point. Declared point `640d362f902a8e47d751f41114261adf63347495ca829e9324a64de54d7177a5` is absent as a header body. `review(public_capture())` therefore returns import `ImportUnexpectedPruningPoint` before the header compare, and SMT export `SmtUnexpectedPruningPoint`. A separate call whose expected point is that same genesis returns `GenesisSmtExportForbidden`. Both stability flags are clear, so the order invariant holds on this capture. Compact evidence on the same review is `InsufficientBlueWork`. `current_adoption` is false.

A synthetic dossier can satisfy the point, header hash, multiset, SMT root, count, and SMT-then-UTXO checks together. `current_adoption` stays false on that dossier too. Caller-supplied equality is not processing history, trusted data, or the declared point header bytes.

## Reproduction

Blood 0.0.22. From this directory, with `BLOOD_TOOLCHAIN_AUTO=0`, `BLOOD_OFFLINE=1`, and `BLOOD_NO_VERDICT_CACHE=1`:

    blood check
    blood lint
    blood test --engine vm
    blood test --engine native --release

No live peer, no wallet, no store write. Existing storage and archival packages are untouched.

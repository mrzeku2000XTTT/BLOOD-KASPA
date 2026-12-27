# Actual archival row222 receipt-partition assembly

A bounded integration regression of the existing qualified sequence/acceptance owner with its new decline-aware receipt partition. No duplicate runtime or independent authority wrapper is created. The staged owner itself executes the same internal qualified_sequence entry that would feed the archive replay.

## Real original scope

The independent complete archive audit explicitly recorded zero genuine declines: Custom450 5,001 blocks with 14,582 accepted source evaluations; Goref1060 266 blocks with 740 accepted evaluations; GorefNoTx contains no ordinary source transactions. This package refuses to fabricate an actual historical decline.

For **one actual original child**, row222 of Custom450:

- The known original 217-output row220 predecessor snapshot is bound to its original canonical header and body. Reconstruct the preceding mathematical sequence branches through row220 using the pinned independent prior fixture/check expressions (not a fabricated serialized lane state). Every prior sequence commitment matches its original header. Original DAG header/body context is reconstructed through row222; no previous UTXO states are replayed.
- Original historical_later.accept_child creates its actual sealed ChildProof for the original row222 ordered source roster [220,216,217,218,219], with actual signature/amount/UTXO validation. All five ordinary transactions accepted, zero declined, total fees 7 sompi, actual successor state 224 UTXOs, root c07c545a01c78102e6c900942990972f47868b17b09d91407871f6b32d16df59.
- The same original checked_sources/receipt_partition/qualified_sequence functions use that ChildProof. Original activity root, lane root, miner payload root and child sequence f32230e3a81088aa41e6c84dd6089ee3dcc8b53f21f6d57314e41217c83312de all match. A different real source receipt cannot substitute for source216.

## Deliberate negative, not original history

Remove exactly the original required outpoint of source216 from a **diagnostic copy** of the validated predecessor records, then invoke the actual historical source-batch verifier. Deterministic MissingOutpoint decline refers to the same original ordinary ID and full hash as the true acceptance receipt. The factored projection removes its ordinary activity and keeps its miner payload. All five original miner payload leaves and root remain unchanged. An independent Python implementation of the existing BLAKE3 domain-tagged sequence/lane/SMT calculations computes the exact changed commitment c634ba5762612a4daed299a607f59d94f2457979df04011464dfca9392373e00 and precise lane/activity/state roots. Native Blood matches each value, but the old child header commitment is different. Both the actual sequence commitment requirement and header-bound preview refuse it. The original genuine sealed ChildProof still works unchanged.

This checks the real entry and exact historical root without repeating the full 320/5000-row UTXO replay, and without claiming a real archived decline occurred. No current-network authority, signing, live peers or persisted writes.

## Reproduce

Pinned Rusty Kaspa v2.3.0 2607c4629fe3eddad4e957247c6955358fc96e04, Blood 0.0.22. Requires the exact previously verified receipt-qualified-archive-sequence, header-bound-sequence-join and archive-sequence-receipt-partition sibling packages.

    python3 blood-port/archive-receipt-assembly-regression/verify.py --rust /path/to/pinned/rusty-kaspa --blood /absolute/path/to/blood --receipt /tmp/assembly-regression.json

Fresh stages with exact source pins and isolated Linux network namespace. VM tests the bounded deterministic decline/role refusal; native tests the same and the actual historical child plus all negative commitment assertions. No full prior UTXO replay is run.

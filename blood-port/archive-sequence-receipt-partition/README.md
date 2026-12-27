# Archival receipt partition: declines, compact activity index and coinbase role

The existing receipt-qualified archive owner already checks a sealed original historical acceptance proof and joins it to actual source bodies. The original archive corpus has no actual declines. Its receipt-partition loop therefore had an untested decline branch.

This bounded source-stage change factors exactly that inner loop into a private helper in the same archive owner. The original checked_sources still selects authenticated historical receipts from its ChildProof. The factored helper checks complete ordinal accounting, exact transaction ID AND full hash for each accepted and declined entry, and retains the payload from the actual source body even when all its ordinary transactions decline. It also explicitly refuses a selected-parent decline and checks the full 20-byte coinbase subnetwork, not a byte prefix. No other owner, storage path or live rule changes.

## Actual original source-derived tests

Pinned Rusty Kaspa v2.3.0 2607c4629fe3eddad4e957247c6955358fc96e04, consensus/src/pipeline/virtual_processor/utxo_validation.rs (collect_mergeset_seq_data). Its global index increments for accepted activities only; payload leaves are emitted for every merged block.

The three real Custom450 source bodies are rows216–218. The test fixture harness invokes the original private source_batch on those checked original bytes. It deliberately uses *partial* spent-output views for a diagnostic roster, not a genuine historical child:

- Original row216 with its needed outpoint absent: actual deterministic MissingOutpoint side-source decline, exact transaction ID/full hash, zero fees; selected-role invocation refuses.
- Original row217 and 218 with their exact independently pinned original spent records: actual ordinary signature and amount validation natively (2 and 1 sompi fee respectively). No signatures are created.
- Hypothetical roster selected217, side216 declined, side218 accepted: the true source acceptance receipts become projected sources through the actual factored helper and content-bound join. Sequence reducer contains three accepted activities (selected coinbase plus two ordinary) with compact global indices 0,1,2; the declined transaction does not advance the index. All three original miner payload leaves remain. The independent BLAKE3 expected native-lane root differs if the decline is incorrectly assigned an activity index.
- Genuine decline identity/ordinal is altered in test copies, receipt omitted, and side decline supplied in selected role: all refuse. The exact coinbase subnetwork differs from a non-reserved user lane starting with byte 1.

This is not a new archived chain transition, not a fabricated ChildProof and not proof of actual declines in the original full archive. The VM arithmetic test has explicit diagnostic ordinals rather than signatures; the separate native test uses actual accepted/rejected source batches. The initial combined VM check reached the 64 MiB VM byte cap; the split preserves the full original native signature check instead of increasing limits or calling partial execution a pass.

## Reproduce

Requires the preceding receipt-qualified-archive-sequence and header-bound-sequence-join source packages and the pinned original Rusty Kaspa fixture checkout.

    python3 blood-port/archive-sequence-receipt-partition/verify.py --rust /path/to/pinned/rusty-kaspa --blood /absolute/path/to/blood --receipt /tmp/receipt-partition.json

Fresh stages, same original owner sources, exact source pins, isolated Linux network namespaces. Only four bounded VM tests and five native-release tests, not another full archive replay. No external data access, live state writes, signing, funds, or current-network admission.

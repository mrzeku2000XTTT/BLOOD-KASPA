# Receipt-qualified selected-chain and UTXO journal scope

This stage extends the existing native archive-persistent-chain-index owner with exactly one additional original archived checkpoint, row222. It consumes the opaque proof from the actual receipt-qualified archive replay (including the factored decline-aware source partition). Before constructing the existing opaque Verified catalogue type it checks that row222's qualified source/accepted/declined counts, original child identity, accepted-past UTXO root and sequence agree. No caller-supplied authority flag or independent new storage engine.

The existing owner still rebuilds every retained state root and exact canonical sorted index pages, computes the full selected-chain paths to genesis, and executes the unchanged existing validated batch WAL and checkpoint codec. The immutable catalogue and active metadata use deliberately separate scope KBAIDX02/v2, KBASRC02 and KBAMRK02. A scope1 catalogue/marker is never interpreted as this scope. The retained record encoding, page layout, key/value codec, state diff and physical journal remain the existing ones. Staging modifies only a private verified copy of original source, not the repository's earlier scope.

## Actual original branch transition

Pinned Custom450 skip-PoW Devnet archive, Rusty Kaspa v2.3.0 2607c4629fe3eddad4e957247c6955358fc96e04. The independent byte oracle first reproduces the old catalogue digest from its original receipt, then computes the new catalogue and exact checkpoint images independently from pinned original source records and checked compressed public transaction receipts.

- New catalogue: 88,577 bytes, 253 distinct output versions, 7 block + 7 reverse-index + 8 output pages. Exact digest 99145b6bf486f7b481ddc6a94aa5f56b85387d8dd4bfe75dea3b20fbe7efd63e.
- Actual 220→222: five ordinary source transactions with qualified original receipts, 217→224 UTXOs (remove five, add twelve). Original root c07c545a01c78102e6c900942990972f47868b17b09d91407871f6b32d16df59, sequence f32230e3a81088aa41e6c84dd6089ee3dcc8b53f21f6d57314e41217c83312de.
- Actual 222→221→222 sibling reorgs: both children have exactly identical typed UTXO records and sequence root, but distinct block IDs and selected paths. Common original ancestor row220, one removed and one added sibling each transition. The existing atomic marker must change together with the unchanged state image. A root-only implementation would miss this.
- All four independently generated physical checkpoint image hashes match. Commit, read-back, clean recovery, exact idempotent retry and checkpoint compaction all pass.

Mutated original source header before proof construction, stale plan after a same-root different-tip commit, and deliberately wrong catalogue scope with recomputed checksum all refuse. The native tests explicitly compare every affected active catalogue/checkpoint/WAL byte before and after refusal. Source-only stage; only isolated temporary private lab files are written and cleaned. This is not the later full physical forward/reverse map engine (the existing paged catalogue retains complete paths and active tip pair/path commitment), not a test of power-loss or concurrent writers, and not current-network admission, public synchronization or real DB migration.

## Reproduce

Requires the verified header-bound-sequence-join, receipt-qualified-archive-sequence and archive-sequence-receipt-partition sibling packages; the pinned Rusty Kaspa fixture checkout and Blood 0.0.22 native toolchain.

    python3 blood-port/receipt-qualified-persistent-index/verify.py --rust /path/to/pinned/rusty-kaspa --blood /absolute/path/to/blood --receipt /tmp/qualified-index.json

The source-pinned verifier builds a fresh temporary workspace, uses isolated Linux network namespaces and checks the exact independent byte oracle. A single bounded archive proof through row222 feeds the original disk owner. VM checks scope refusal; native checks the actual three-transition private store. No public peers, signing, mining, funds, live authority or existing node state changes.

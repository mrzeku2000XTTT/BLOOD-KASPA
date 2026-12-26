# Pruning import → sole-parent virtual calculation/commit ordering

Pinned Rusty Kaspa v2.3.0 source (2607c4629fe3eddad4e957247c6955358fc96e04), Blood 0.0.22. Archive-only read-only differential extending pruning-point-transactions-rust-differential. No real stores, current state, production admission, signing, funds or public network.

## Actual inputs and scope

Both points are from the exact original Custom450 Devnet skip-PoW test archive. Complete actual already-observed UTXO and KIP21 lane snapshot wires, point body, canonical header, original accepted-state root and full original selected-chain preimages/DAA/PMT samples are independently pinned. Original point602 has two genuine archived direct sole-parent children603/604 whose exact roots/sequence are the same. **Point206 has no actual direct sole-parent child** in the original source: the modeled virtual with that point as its only parent is hypothetical, derived from its actual body, actual complete rooted state, actual snapshot lanes and verified original ancestry. It does not equal multi-parent child211/212.

| Point | Virtual DAA/blue | Bits | PMT ms | UTXO rows before→after | Add/remove | Result |
|---|---|---:|---:|---|---|---|
|206|204 / 205|505086458|1231006606918|198→203|5 / 0|hypothetical virtual from actual inputs|
|602|602 / 603|506181093|1231006989659|987→992|6 / 1|actual children603 and604 match|

Point206 virtual root 0cade0a66cca34be912c401fcbb5fe160e6aba5f48317efb3f7b572fdf97e249, sequence bca5099bc611e5544afacd30c46e3a3b2968d10db3a717bf1a34934e81e889c4. Point602 root a7a5755c10410f80ff3a20fade7a499f76ef3a14eb515be4b9412b7e4109f189, sequence 14b776edb6a33d569f4b7a8188ae74a7642642febd3afd68d035a89475692f17. Original point's own coinbase outputs and accepted ordinary apply with the **virtual** DAA, not point's DAA; point602 noncoinbase fee1 retained. Updated inactivity shortcut blue scores4 and402 derived from actual selected first-parent header preimage path.

## Compiled original reference

1. Prior exact contextual-rust-reference-differential selected original sampled window/target/median methods run **cold**, on 605 actual source header/verified prior GHOSTDAG rows, for two precisely modeled singleton GHOSTDAG contexts. No expected membership or numeric outputs supplied to the Rust window execution. Original outputs and memberships frozen in WINDOWS.json; independently recalculated numeric arithmetic from actual samples plus original equality for children603/604.
2. Preceding point qualification original source stage immutable. In a distinct stage the original processor.rs::import_pruning_point_utxo_set tail, calculate_and_commit_virtual_state, calculate_virtual_state and commit_virtual_state run in the same model. Original utxo_validation.rs::UtxoProcessingContext::new, calculate_utxo_state, validate_transactions_with_muhash_in_parallel (serial fold and Vec semantic adaptation), previous actual original transaction-population/validation methods and VirtualState::new execute. Original utxo_diff.rs::add_transaction,add_entry,remove_entry,with_diff_in_place and original collection operations run. Original MuHash implementation, element builder, preimage and transaction extensions execute with exact keyed BLAKE2b/ChaCha public adapters and OpenSSL BN modulo 2^3072−1103717 multiplication/inversion in place of upstream U3072 limbs. Independently recompute original full snapshot MuHash before differences and compare normalized 384-byte accumulator and complete resulting UTXO recomputation.
3. Exact selected-point virtual group, full original source-body ID pins and verified window values are semantic adapters; previous actual public P2PK verifier/compiled original sighash used for point's own Full check, then original SkipScriptChecks on selected-parent replay. Original virtual commit emits one modeled batch: accumulated UTXO diff, virtual state, selected-chain path (empty postimport singleton). Reward payload parse, composed UTXO lookup/store locks explicit bounded semantic adapters. Original full compute_seq_commit or SMT processor is **not compiled here**: independent actual-snapshot-derived sequence answer is passed only after checking original calculated acceptance order, root, diff, DAA and fee. Native Blood below recomputes actual sequence; point602 matches genuine two original headers. No RocksDB, real lock/parallel execution, unknown script VM/covenants, historical status or actual state write.

**Important ordering:** after prior point/root preflight and own-transaction validation, original partial UTXOValid/multiset batch occurs *before* fallible DAA/PMT calculation. Both injected DAA-window and PMT-window errors on each fixture preserve partial marker but skip virtual batch. Modeled atomic final DB-batch rejection triggers original unwrap panic (caught in test harness only) after partial marker; modeled virtual map/state remains unchanged. Original p602 missing-own-input diagnostic refuses before partial or virtual batch. Six postpartial failures and one prepartial control, two actual positives. No real DB crash recovery, physical atomicity, or rollback of already-written original partial point marker.

## Native Blood

kaspa.historical_indexed.review_pruning_virtual takes existing opaque point-own-transaction proof, exact original body and complete imported rows, full small parent lane set, canonical selected header preimages and actual window sample preimages. It checks source-fixed numeric membership IDs; exact sampled target and PMT arithmetic from prior Blood source. Actual same parent lanes read from previous captured SMT metadata/chunk in native tests, independently root-recomputed and cryptographically bound against point sequence, prior shortcut and parent sequence. Old/new shortcut chain checked via hashes and blue thresholds. No fake Branch authority or incomplete history acceptance.

Existing verified historical index/own P2PK verifier replays real original selected point into an immutable virtual-only candidate at next DAA. Native MuHash update produces new exact UTXO root. Actual ordered point-source lane activity and miner payload used to recompute KIP21 context, new active root and sequence with exact new shortcut. Output matches independent Python and original source roots. VirtualReview has no state-write or current issuer. Native tests reject corrupted actual lane, selected path and missing numeric window, and expose distinction p206 hypothetical/p602 genuine child commitments. Pure test verifies both original sampled windows and selected header chain thresholds, malformed samples and ancestry; VM runs same pure test. No actual UTXOValid or virtual status written.

## Reproduce

Prior verifier source ledgers and all new original path pins checked. Original reference uses local pinned rustc1.85.1, libsodium23 and libcrypto3, no full Cargo node or network. Blood native uses pinned compiler and LLVM19.

    python3 run_reference.py --stage /tmp/pruning-virtual-check --rustc /path/to/rustc
    BLOOD=/path/to/blood python3 run_blood.py --stage /tmp/pruning-virtual-check/calc --engine native
    BLOOD=/path/to/blood python3 run_blood.py --stage /tmp/pruning-virtual-check/calc --engine vm
    BLOOD=/path/to/blood python3 run_blood.py --stage /tmp/pruning-virtual-check/calc --engine privacy

All fixture files inspectable source or compact JSON; no opaque capture duplication or binary artifacts. Runtime fixture/capture projections derived temporarily from prior source-pinned packages.

# Pruning-point own transactions: compiled original Rust differential

Pinned Rusty Kaspa v2.3.0 source (`2607c4629fe3eddad4e957247c6955358fc96e04`), Blood 0.0.22.

This extends the prior `pruning-utxo-chunk-rust-differential` point/root preflight, position-marker and virtual-copy comparison to the original **post-copy own-transaction qualification** and partial multiset/status marker/virtual-calculation dispatch. It is a bounded read-only comparison against actual previously observed archive snapshots and public original bodies. No physical DB writes, signing, funds, current network authority or virtual-state commitment.

## Actual independently bound data

The exact original public Custom450 skip-PoW archive gzip and two previously observed isolated archival UTXO streams are independently checked. The fixture derives canonical original header hash, complete ordered transaction hash preimages/Merkle root, source and capture checksums, exact pruning point's first direct parent, and the entire UTXO root from the decoded actual UTXO wire, not a selected or fabricated prevout. The pinned archive profile has maturity 200 DAA, storage mass parameter 10000 and mass-per-sigop 1000 (not current TN10).

| Original point | Complete imported UTXOs | Own body tx | Own ordinary qualified |
|---|---:|---:|---:|
| 206 | 198 | 1 (coinbase) | 0; vacuous noncoinbase predicate |
| 602 | 987 | 2 | 1 genuine original native v0 P2PK Schnorr |

Point602 exact input outpoint `937fbaaf3b71ac8ef8c9496b06c5a3ed3abc9d5c768312fe761356154791189a:0` is **not coinbase**, 21,484,374 sompi with accepting DAA597. Header DAA601 is both POV and block DAA; the first direct parent is `866552947cd3b78d6508c8fc7833cd6aaa13f7340f244c0d4eda18313bc9efa4`. Existing original signed bytes qualify with fee1 sompi, exact committed storage mass0, original sighash `a8e903373dba5d453b2b213bffa66a95d84241117bde2f51aa67150c3e6bb432`. No new signed transaction. Full independent expected source, header and body identities, root and captured field25/34 pins in `FIXTURES.json`.

## Original reference boundaries

Selected pinned original method bodies are compiled and executed:

- `consensus/src/pipeline/virtual_processor/processor.rs::import_pruning_point_utxo_set`, exactly from `let virtual_read ...` after the prior verified preflight/copy, including deriving selected parent, requiring all noncoinbase own transactions, constructing/writing partial multiset+UTXOValid batch and requesting virtual calculation with only the point as parent.
- `utxo_validation.rs::{validate_transactions_in_parallel,validate_transaction_in_utxo_context}` (trusted prior body isolation means independent txs; serial iterator adapter preserves index/filter semantics).
- `tx_validation_in_utxo_context.rs::{validate_populated_transaction_and_get_fee,check_transaction_coinbase_maturity,check_transaction_input_amounts,check_transaction_output_values,check_mass_commitment,check_sequence_lock,check_feerate_threshold,check_covenant_info}`.
- Current pinned `mass/mod.rs::{calc_contextual_masses,calc_storage_mass,utxo_plurality}`, exact constants and relevant cell conversion implementations; exact covenant-context construction (actual v0 none); exact original `hashing/sighash.rs` Schnorr hash path, type predicates, byte writer and original signing-hash macros. BLAKE2b adapter is local libsodium; independent public BIP340 verification uses local OpenSSL EC/BN operations (not a signer, not the original Rust full script VM). Its output also matches independently verified Python public signature and Blood-native signature verifier.

The model uses exact prior known root and complete typed rows in read-only map, serial thread-pool adapter, modeled selected parent/sequence accessor (P2PK does not query history), typed body from independently verified fixture, and event-recording stores. The `calculate_and_commit_virtual_state` adapter records request and optional injected error only. No RocksDB, actual threadpool, full script VM, original serde/prost, original reachability or live context, general covenant/seqcommit script, or actual virtual-state calculation. No new point root computed by the Rust post-copy model: prior exact chunk/MuHash proof and independent fixture root check provide this precondition. No actual stable marker or real status is changed.

**Ordering finding:** both actual snapshots qualify in this restricted original method scope. A missing input, immature coinbase predicate, unmet sequence lock, over-spend, incorrect storage commitment, invalid signature or invalid sighash type, and a mixed valid/invalid own roster all refuse before modeled multiset/status partial batch or virtual request. All controls are artificial mutations for predicate diagnostics only, not acceptable alternative committed bodies or snapshot roots. More importantly: if the subsequent virtual calculation errors, the original partial multiset/status batch has already executed. Two controlled post-marker exceptions measure that exact ordering; this is not all-or-nothing rollback or completed consensus.

## Blood native read-only composition

The existing private historical index/verification code is staged byte-identically; the new generated private adapters `point_check` and `point_bind` use those exact existing method bodies with only function/whitelist substitutions, and accept two explicit canonical archive identities. The prior complete physical-prefix math proof and strict actual field25+34 wire review, original body and full UTXO state are joined in `kaspa.historical_indexed.review_pruning_point`; it requires matched opaque `kaspa.utxo_prefix.WireReview`, exact point/root/count/chunk, complete rooted typed state and every own ordinary transaction. The sealed `PointReview` exposes exact point/parent/DAA, rows, bodies, own digest(s) and fee. All current authority, partial-state-written and virtual-committed booleans remain false, and `current_point_status` refuses unconditionally. Exact post-copy partial status/virtual behavior is independently modeled by original Rust only, not a Blood physical write.

Both native actual positive fixtures and synthetic private predicate controls pass. Mutated original state refuses root binding, wrong original body/point refuses, missing input/immaturity/sequence/value/mass/signature/hash-mode private diagnostic controls fail, no output authority. The prior body parser/validation and signature verifier remain separately used. Older fixed tx codec package in staged wire engine is byte-identical to core txcodec (all three source hashes checked), so only two staged package-name aliases are modified; no frozen dependency or original source is edited.

## Reproduce

Use the prior verified original reference compiler (rustc 1.85.1; local libsodium 23 and libcrypto 3) and Blood 0.0.22 native toolchain.

```sh
python3 run_reference.py --stage /tmp/pruning-point-check --rustc /path/to/rustc
BLOOD=/path/to/blood python3 run_blood.py --stage /tmp/pruning-point-check --engine native
BLOOD=/path/to/blood python3 run_blood.py --stage /tmp/pruning-point-check --engine vm
BLOOD=/path/to/blood python3 run_blood.py --stage /tmp/pruning-point-check --engine privacy
```

No network activity. Exact original/staged source pins, actual fixture pins, comparison transcript and verification logs accompany this package.

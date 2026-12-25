# Bounded block-body isolation (v0.10)

The actual Blood procedure checks the ordered body of a supplied, supported block against its known header transaction-hash Merkle root. It composes four existing implementations: the canonical body preimage parser, transaction full-hash/ID codecs, ordinary Merkle tree, and typed transaction-isolation/noncontextual-mass validator. There are no caller-supplied leaf hashes, transaction IDs or mass estimates replacing the actual calculations.

## Public entry and bounded representation

`kaspa.block_body_validation.validate_body(preimages, expected_root, limits) -> Outcome`

Inputs are concatenation-free arrays of canonical **full transaction hash preimages**, in block order, and a 32-byte expected ordinary transaction Merkle root. They are not P2P wire messages. The parser checks shape and exact roundtrip. The adapter converts each parsed v0/v1 input into the existing transaction validator's explicit signature-count or compute-budget commitment type, and checks fixed digest/subnetwork widths. Covenant-binding outputs and versions outside 0/1 are not representable in this parser and fail closed.

An accepted result includes totals for compute mass, transient mass and summed **storage commitments**, not a contextual storage-mass calculation. `.Accepted` means only supported body isolation rules passed. Invalid canonical shape, unsupported versions/covenants, or exceeded local resource bounds return `.MalformedOrUnsupported`, distinct from pinned rule failure. The existing parser/codec limits include 128 transactions per body, 65,536 bytes per preimage, 128 inputs/outputs per parsed transaction, 8,192 bytes per script, and a 1 MiB aggregate preimage maximum. This module additionally caps total input rows at 4,096 to bound explicit duplicate checks. These are local prototype limits, **not Kaspa protocol limits**.

## Exact upstream body rule order for supported inputs

1. Nonempty transaction list.
2. Full-hash Merkle root matches the supplied expected root. The expected and computed digests are returned on mismatch.
3. The first transaction is coinbase and no subsequent transaction is coinbase. Exact coinbase subnet is byte 1 followed by 19 zero bytes; the multiple-coinbase diagnostic retains the upstream zero-based position within the tail slice.
4. Each transaction passes the actual typed, independent isolation validator; a failure reports the computed transaction ID and typed rule.
5. Sum actual noncontextual compute/transient mass and each transaction's declared storage commitment separately with saturating u64 addition. Check compute before transient before storage on each row.
6. On each noncoinbase row, check the distinct-lane count then cumulative per-lane gas. Native subnet is counted as a lane according to pinned source; coinbase is excluded.
7. Reject duplicate computed transaction IDs (which are different from full transaction hashes).
8. Reject repeated existing input outpoints within the block, after prior transaction-level duplicate checking.
9. Reject an input referencing any output created by a transaction in the same block, regardless of relative position. The output index must actually be present before classifying it as a chained transaction.

The pinned TN10 limits returned by `default_limits()` are compute 500,000, transient 1,000,000, storage commitments 500,000, maximum 50 lanes and 1,000,000,000 gas per lane. Noncontextual mass factors 1 byte / 10 script byte are exactly the pinned settings. Transaction commit-specific factors and per-transaction bounds come from the existing transaction validator. Custom block dimension/lane and transaction-size limits are explicit trusted replay parameters. No live network/config fetch exists.

`kaspa_body.parse_full` and canonical transaction re-encoding run before the ordered body rule checks where needed to obtain supported typed transactions and their real identity; malformed/unsupported local input is a wrapper result, not a Rust body rule. Hash/ID/validation algorithms are not copied into this module. Explicit pairwise duplicate scans and small lane lists are bounded reference algorithms rather than the upstream hash-set/map performance implementation.

## Evidence

The independent Python oracle reads original Go-origin corpus JSON, verifies the same expected header root with standard-library BLAKE2b, uses an independent mass calculation and fixed fixture transaction-ID serialization (BLAKE2b for v0; the previous independent Python BLAKE3 reference for v1). It uses the established separate Python full-preimage/Merkle oracle from `cli-replay/replay_go_bodies.py`. Neither Python-calculated digests nor masses are inputs to the Blood validation routine; these are expected results checked against actual runtime values.

Five historical non-genesis sample bodies across three public source corpora (eight transactions total):
- goref-1060-tx-265-blocks, rows 1 and 207. The three-transaction body at row 207 matches the original Merkle root and expected compute/transient totals 4,072/2,528, storage commitments zero.
- goref-notx-5000-blocks, row 1 (coinbase only).
- goref_custom_pruning_depth, rows 1 and 212. The two-transaction body at row 212 matches the original Merkle root and expected totals 2,036/1,264, storage commitments zero.

28 deterministic generated synthetic cases plus one direct declaration cover mixed v0/v1, first-failure precedence, coinbase order/count, real ID equality with changed full hash in both transaction versions, duplicate input outpoints, same hash/different output index, chained transactions before/after their creating body row, exact mass/gas boundaries, per-lane separation, pinned 50-lane acceptance/51st-lane rejection, storage sum saturation, malformed preimage/root, local body size cap and exact pinned limits. Source file SHA-256, original Merkle roots, replay selections and expected outcomes are recorded in fixture-manifest.json.

A specifically tested outpoint index outside the body's created output range passes the no-chained check: this is correct for *isolation*, and **does not mean that referenced UTXO exists or can be spent**.

## Source pins and reproduction

- `consensus/src/pipeline/body_processor/body_validation_in_isolation.rs`, SHA-256 `d8278a4e88859717eb369dc77eda66018ccb40d7530793db779e9745ca5ca218`.
- `consensus/core/src/config/params.rs`, `dde48b628f602de112eb999285901257347f74f7c3811caa8e8eb016e2ded233`.
- `consensus/core/src/config/constants.rs`, `e7994573e3cd7fa8e558ef12dd7366beb1a1ef2579a7093fe6666c793a5ea5e1`.
- `consensus/core/src/hashing/tx.rs`, `b89996b5393a526dd4e1b8b7aeaee4f4dbad515252d9e12b6e2d288a7d8f6d4d`.

Use verified Blood 0.0.22 and isolated native Clang 19.1.7, with a sufficiently large private workspace temp directory:

```sh
python3 generate.py --check
export TMPDIR=/absolute/path/to/private-workspace-temp
bash test.sh
```

The source-only test runner stages canonical body, txcodec and merkle workspace package files plus the existing independent transaction-validation package into a common temporary workspace. It leaves that path printed for audit. No dependency tests are counted as new declarations. Check, VM/dev/release native tests, and lint all passed. See VERIFICATION.md.

## Explicitly outside this module

No full block admission or proof of chain-state validity. The expected Merkle root is supplied, not a verified block header; pair this with independent header verification separately. The version path is v0/v1 without covenant bindings, and the archive selection is five historical samples, not a claim to have rerun full body isolation over all 10,268 archived blocks. Contextual UTXO existence/value/maturity, script/signature execution, fees/subsidy, contextual mass and storage commitment verification, required activation state, selected-chain/pruning rules, database/network state, and production resource policies are unimplemented here. All tests are offline verification, not real transactions or spending.

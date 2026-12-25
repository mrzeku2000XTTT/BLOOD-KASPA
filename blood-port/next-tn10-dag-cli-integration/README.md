# One unified native Testnet 10 executable: DAG, proof and transaction/commit gates

Source branch is BLOOD-KASPA, stable protocol reference Rusty Kaspa
v2.3.0 `2607c4629fe3eddad4e957247c6955358fc96e04`. This is a **native Blood
offline acquisition/review executable**. It is not a genesis-to-tip synced
node, and still has only the locally authenticated genesis row.

This directory composes existing separately verified modules, without editing
them or creating another node:

1. The frozen `next-tn10-proof-cli-integration` native acquisition,
   locator/no-shared request and historical proof-terminal progression stage.
2. The verified `next-tn10-dag-context-integration` read-only bounded
   reachability/conditional selected-parent and numeric membership review.
3. The independently prepared `next-tn10-tx-commit-cli-integration`
   transaction-context and commit-preparation overlay.

The old candidate-review command's durable catalogue checks, no-admission
barriers and source binding are preserved. Extra output separates visible
conditional work/hash ordering and local roster membership from authenticated
selected-parent/merge-set authority. Missing history is never turned into
false ancestry or an accepted block.

## Actual fixture, not invented node state

The regression reopens a disposable copy of the genuine archived TN10
24-header capture's already produced native acquisition store. The archived
store receipt and public source fixture manifest are checked by exact pinned
SHA-256. All **70 original durable files** must match their producer's
independently saved hashes. The test reads the actual roster container,
recomputes canonical source seal and each header identity from exact raw bytes,
then derives direct parents, unresolved ancestry frontiers, conditional
selected-parent order using declared work and hash, and locally provable
conditional membership by independent graph traversal.

The native subprocess must match these exact results for four genuine
candidates: row0 (three missing direct parent headers), row2 (both direct
headers visible but membership unresolved through distinct missing roots),
row20 (equal declared work, tie broken by hash, conditional two-member
numeric roster), and row23 (the current captured target, singleton
conditional roster). **All lack authenticated historical parent status.**
The same node generation and durable write barriers must remain intact.

On that **same executable and generation**, a locally encoded no-shared
locator derives the exact next v11 request (official protoc field 48).
The original official 251-level genesis proof transcript is reassembled from
recorded bytes and replayed without connecting to a peer. It cannot prove
the captured current pruning point or authorize a next state request,
import, or candidate admission. The currently archived data is not a
newly observed peer exchange. All queries/refusals verify byte-for-byte
unchanged original and copied state files.

## Actual release proof

The combined release built successfully with **Blood 0.0.22**, passed
`blood check native-acquire` and zero lint findings, and has SHA-256
`dc9b1deb0eaf8ef1997bcae5582aeb752bc1dccad6e11c46db456216033ad68d`.
The frozen combined staged source ledger is
`d8f44230558b3ba191d181d4668a32954a9883df48c1e8525a3ed38fba5fc058`.

**10 actual native subprocess invocations passed**: 4 candidate reviews
with the exact independent expected parent/frontier/conditional rosters
(18, 17, 17 and 16 outstanding write barriers respectively), independent
repeat checks, explicit unknown-candidate/wrong-pin refusals, and proof
progression before/after the complete original 251-level genesis receipt.
It returned `820300` as an exact offline next-proof request and then
`LocalGenesisCannotAdvance`; no current remote proof or state import was
authorized. Every byte of all 70 source and copied durable files matched
before and after every invocation.

The independent transaction/commit worker exercised **the same binary**:
two real captured candidate bodies with 102 and 48 input references
(150 exact independently checked outpoints), missing-parent / missing-selected
blockers, two refusal calls and all 70 state files unchanged. No commit plan
or UTXO state write was authorized. The independent storage worker also
exercised the shared executable in 10 further native calls, explicitly
refusing a valid-shaped but wrong projection and hypothetical candidate
coinbase root for both exact candidates. All copied 70-file state and
projection snapshots remained unchanged.

See `stage-receipt.json`, `build-verification.txt`, `verification.txt`,
and `native-regression.json` in this directory for actual stage/build/runtime
receipts. The transaction/commit worker's separate verifier and result are
in `next-tn10-tx-commit-cli-integration/`.

## Reproduce

Requires the pinned Blood toolchain and native compiler, a locally hydrated
upstream v2.3.0 reference source, the existing immutable captured24 store
matching the verifier's source receipt, and an available protobuf compiler.
The previous terminal stage may be supplied to avoid restaging it; its
source files are copied without hidden build caches. Only harmless formatting
of the copied workspace manifest is normalized for the prior DAG overlay.

```sh
python3 -B build_and_test.py /path/to/hydrated/source /path/to/capture24 \
  --receipt /path/to/output/combined-review.json
```

The runner checks/lints and builds once in a disposable workspace, then runs
the independent DAG/proof verifier and the transaction/commit runtime
verifier on that one executable.

There are no public peers, live IBD, mining, keys, signer, funds or remote
state writes. The native executable remains blocked pending independently
authenticated current predecessor history, pruning proof, DAA/PMT,
full consensus checks and accepted-past UTXO state.

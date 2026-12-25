# Bounded root-checked consensus replay driver (v0.10)

Pure offline integration of the actual standard-transaction replay
orchestrator, actual immutable accepted UTXO state and exact MuHash3072
before/after commitments. The output is an independently reproducible
**local replay preview receipt**, not a complete Kaspa block or virtual
state acceptance certificate.

## Correct root scope

Upstream a candidate header's `utxo_commitment` commits the selected-
parent-to-candidate state of **accepted historical source transactions**
in its past, not the state after executing the candidate's own body.
This driver checks a separately authenticated and explicitly selected
standard non-coinbase accepted-past **subrange** and its independent before
and after state roots. It does not compare a candidate's own transaction
sequence to its header commitment. Actual candidate source-block binding,
coinbase accounting, header/body/pruning and accepted virtual merge order
remain external completeness requirements. No root or ordered source
membership is inferred from an uploaded list, a valid signature or a
self-consistent locally computed state.

## Authority and ordered replay

The caller must explicitly attest:
- independently authenticated predecessor/successor **MuHash** roots;
- authoritative source-header DAA/PMT contexts and ordered accepted
  reference roster, with source membership/ordinals externally proved;
- actual complete trusted prestate UTXO witness and accepted order;
- remaining source rules and coinbase accounting already independently
  resolved (the inherited `kaspa.replay_orchestrator.Trust`).

These booleans are **trust declarations**, not cryptographic verification
of the claimed external history. Every missing authority has a separate
error. No such authorization is manufactured from a local partial result.

`check_order(sources,refs,items,pov)` checks the separate authenticated
ordered references against the actual supplied wire packets. References
name the source index, non-coinbase ordinal, exact ID and full hash;
actual items must match these source/slot indices and the real peer-body
decoder's derived ID/full hash. Source IDs must be distinct and non-
sentinel, source indices nondecreasing, same-source ordinals strictly
increasing, and no duplicate IDs across sources. Slot zero (coinbase)
is excluded. Malformed wire, oversized input, wrong reference and missing
or reordered accepted input fail before any signature or state preview.
This confirms alignment with the authenticated **supplied** accepted roster;
it does not derive that roster from an arbitrary candidate DAG or prove
source body membership independently. Sources with no accepted standard
rows may be skipped in an accepted subrange.

`replay(rows,expected_before,expected_after,sources,refs,items,pov,authority)`:
1. Checks all authority and width/size bounds. Constructs actual validated
   logical UTXO state and independently recomputes the real complete
   MuHash3072 from supplied rows. Compares to separately claimed
   authenticated before root, rather than accepting a matching caller
   assertion or updating an unrelated state.
2. Checks exact ordered reference/packet binding as above.
3. Groups contiguous accepted rows by source. Each such group uses that
   source's own authenticated header DAA/PMT and common separately
   authenticated POV DAA. Calls the actual
   `kaspa.replay_orchestrator.preview_standard_order`, which resolves
   current UTXOs, performs real full supported contextual/signature checks,
   creates accepted-state witnesses from actual IDs/fees/entries, and runs
   exact immutable accepted-state replay. It never accepts a fake signature
   verdict, independently asserted fee, or opaque caller-made accepted
   result.
4. Independently materializes the actual per-group net diff into full row
   witnesses (every removed old record must match exactly). Rebuilds
   prior logical `State` from these rows and compares it to actual replay
   state after each group. Accumulates actual transaction receipts and
   checked total fee/storage/compute/transient values. Multi-source
   support here coordinates distinct external header contexts, not
   automatic merge-order determination; the underlying orchestrator's
   current supported transaction subset remains native v0, one input,
   canonical P2PK/P2PK-ECDSA, no covenant/coinbase replay. Other cases
   reject; no artificial accepted transaction is manufactured.
5. Rebuilds actual full successor MuHash from materialized final rows and
   compares to independent authenticated successor root. It verifies this
   logical state equals actual per-group results. Composes net difference
   from initial and final rows, and checks real UTXO apply/revert in both
   directions. A failure at any step returns no advanced state/receipt;
   supplied rows are read-only and no database or chain state is written.

A `Receipt` is private data constructed by that replay only (its public
getters expose before/after roots, rows, final logical state, net diff,
accepted count, fee and mass totals). `verify_rolling(receipt)` optionally
cross-checks real incremental MuHash application of the exact net diff
against the independently rebuilt successor state/root. This is separate
from whole-state verification because 3072-bit binary inverse normalization
has significant bounded VM cost.

## Reproducible local receipt

`receipt_bytes(receipt)` serializes a **local versioned diagnostic format**:
- literal ten-byte `BRDRIVER01` magic; 32-byte before/after roots;
- common POV u64, source roster count u64, source hash and DAA/PMT u64;
- accepted reference count u64; for each actual accepted transaction:
  source index/ordinal u64, exact 32-byte transaction ID and full hash,
  fee/storage/compute/transient u64;
- aggregate fee/storage/compute/transient u64;
- two complete sorted state sections (before, after). Each section has
  u64 row count and each row has u64 byte length and the exact
  `kaspa.utxocommitment.utxo_bytes` representation.

All these integer format fields are LE. Sort each UTXO section by raw
transaction ID lexicographically, then numeric output index, so irrelevant
input row insertion order cannot change the receipt. `receipt_digest` is
keyed BLAKE2b-256 with literal local domain `BloodReplayReceiptV1` over
these exact bytes. The receipt does not include executable transactions
or private keys; their canonical IDs/full hashes match the checked ordered
wire inputs. This local digest is **not** either real UTXO MuHash root,
accepted-ID Merkle root, KIP-21 SMT/sequence commitment, wire message or
Rust database format. No production state-root or true full admission
claim is made by its equality.

Lab bounds: 16 ordered source contexts, at most 32 accepted standard
transactions in total, 2 MiB aggregate protobuf wire, 256 rows/1 MiB
canonical UTXO row preimage capacity per materialized state, 4 MiB local
receipt bytes and underlying state/accepted replay caps. Signed DAA
domain restricted to nonnegative representable i64 values. Aggregate mass
is accounting for accepted source subrange, not a proof of one block's
mass limit.

## Verified evidence

The only positive signature reference is the pinned upstream public
`check_signature_test` original Schnorr witness, supplemented by the
previous independently derived mass 144 and synthetic later supplied
header/POV context 32,023,768. It is paired with the independent Python
exact record/UTXO preimage oracle and actual BLAKE2b/ChaCha20/MuHash integer
arithmetic. The generator uses existing public affine signature witness
and independent structural serialization and ID/full-hash calculation;
no new signatures, private keys, source-chain proof or actual UTXO are
constructed. The source hash is deliberately fictional and trusted in
this synthetic exercise. Original and successor states contain the exact
public test record plus fictional untouched record. Independent receipt
oracle packs all bytes above and hashes them. Actual checked signature
consumes input amount 20,879,456,551, creates outputs 10,360,487,799 and
10,518,958,752 at actual transaction ID indexes 0 and 1, fee 10,000,
storage 144, compute 2,036, transient 1,264. Actual whole-state before/
after MuHash and exact local receipt digest match the independent oracle.

Eight tests cover:
- signed positive with independently expected roots and exact stable
  receipt despite reversed input row order, correct new rows and net
  inverse;
- incorrect predecessor root, duplicate prestate records and malformed
  root width;
- genuinely successful signed context, but incorrect successor root
  refuses receipt;
- independently correct before root over *wrong populated key* still
  rejects original signature (matching commitment cannot authorize spend);
- actual packet/reference/source/ordinal ordering and malformed/wrong
  wire/duplicate rejection;
- explicit external authority gates;
- valid first-source staging then actual unsupported-v1 second source
  fails atomically without giving partial state;
- real rolling MuHash cross-check on the independently predicted exact
  same before/after rows/net diff. This last test is a separately
  constructed private fixture receipt only for incremental arithmetic,
  rather than re-running signature and inverse in one VM case. It is
  not an independent new transaction-authorization claim.

No real current complete source/chain context or production UTXO snapshot is
provided. No positive full-block acceptance, generalized multi-input/
covenant, independent source membership/accepted merge ordering, automatic
coinbase, or persistence claim. No live network, signing, mining, keys or
funds.

Run with verified Blood 0.0.22 and native Clang 19.1.7:
```sh
python3 generate.py --check
export TMPDIR=/absolute/private/workspace-temp
bash test.sh
```
The runner stages actual earlier exact source files in one temporary Blood
workspace. Shared target/transaction codec/Merkle/header parser copies are
verified byte-identical, and only staging manifests adjusted to deduplicate
namespaces and dependency paths as in the prior orchestrator. The
independent MuHash generator imports only the earlier arithmetic
definition prefix, without running its writes. Original modules are
untouched. See VERIFICATION.md and fixture-manifest.json.

Pinned Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`:
- `consensus/src/pipeline/virtual_processor/utxo_validation.rs`: accepted
  historical source order and `verify_expected_utxo_state`, actual header
  commitment, sequence commitment, pruning, coinbase and final contextual
  transaction qualification (other gates remain required);
- `consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs`:
  original public test signature and contextual UTXO rules;
- `consensus/core/src/muhash.rs`, `crypto/muhash/src/{lib,u3072}.rs`: exact
  UTXO data and actual MuHash;
- `consensus/core/src/utxo/utxo_diff.rs`: outpoint state transition.

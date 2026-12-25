# Offline consensus replay orchestrator (v0.10)

A bounded integration slice combining actual wire decoding, local queued
header/body subset review, trusted standard transaction-context validation
and immutable accepted-transaction state replay. This is **not** a full
Kaspa node or an automatic block-acceptance gate. No state/status is
persisted, no networking, signing, mining or broadcast.

## Two explicitly separate paths

### 1. Queued block review and gated preview

`stage_and_preview(queue,header_preimage,claimed_hash,wires,clock,anchor,
previous,pruning,base,plan)` decodes the exact ordered supported P2P
TransactionMessage bytes through the actual prior peer-body decoder. Each
transaction's full canonical hash preimage is produced by that decoder, not
an independent caller-provided substitute. The resulting ordered body list
is queued against the actual candidate's canonical header and hash. The
existing queue applies real bound-body isolation and combined actual
header/body review; a differently bound body cannot reuse an old queue
result. Byte-identical canonical duplicate input is permitted. Noncanonical,
malformed, covenant-bearing output wire or unsupported structural forms
fail closed. No missing body bytes are reconstructed.

Only actual queue `AwaitingFurtherValidation` — its header partial pass,
body isolation pass, and trusted known parent bodies — may reach the
transaction replay step. In particular, pending tasks, missing ancestor
context, invalid ancestors, rejected headers, retryable body and
unsupported proof do not produce a UTXO preview. The queue is allowed to
retain its submitted local header/body diagnostic; the supplied base UTXO
state is never mutated. A header accepted into this local queue is not
admitted to the blockchain.

Even after the queue's implemented subset:

- Caller must independently attest authoritative complete current UTXO view,
  accepted transaction subrange and source ordering, all remaining source
  rules, and resolved coinbase accounting. Those explicit assertions
  cannot be inferred from the queue, a successful signature or a body
  hash. Missing gates are individually reported, not defaulted to true.
- `BlockPlan.accepted_slots` is a strictly increasing list of known accepted
  **non-coinbase** indices from the exact queued body, not automatic
  acceptance of all source transactions. Index zero is never replayed by
  this path; external source/coinbase context and the appropriate UTXO
  state must already have been established. Duplicates, unsorted and
  out-of-range indices reject. Empty list is unavailable for this
  transaction replay preview.
- Derive absolute lock-time DAA and PMT from the actual header subset
  report instead of accepting caller-provided replacements. The caller's
  authenticated POV DAA remains an explicit input for relative locks,
  maturity and new output point-of-view score.
- Only then call the same standard-transaction preview implementation
  described below. Any new error returns no partially advanced UTXO view.

The prior public source has valid isolated header+body records but not
complete authenticated current predecessor history. **No real public
block has passed this full gated queue-to-state path in the test suite**.
Its unavailable-context result is an essential verified behavior, not a
claim of completed consensus.

### 2. Explicitly trusted standard non-coinbase order preview

`preview_standard_order(base,wires,HeaderContext,Trust)` is separately
available for already authenticated accepted **standard non-coinbase
subranges**, with one common trusted source-header/POV context. The caller
must independently establish all four external trust gates above, including
actual source acceptance/order and already resolved coinbase accounting.
It is not a shortcut for the queued full-block gate. Synthetic tests use
explicitly fictional trust contexts solely for mechanical replay
verification.

For each supplied transaction:

1. Decode its exact wire bytes using existing peer-body parser to actual
   canonical hash preimage, ID and full hash. Require supported native v0,
   exactly one input, 1–128 outputs (existing validator limit), no covenants
   and standard v0 P2PK/P2PK-ECDSA previous-output scope. Unsupported
   version/multi-input/covenant/coinbase inputs cannot progress through this
   initial orchestrator slice. A malformed/unsupported output covenant
   encoding fails in the conservative existing peer parser.
2. Look up the exact actual input record in the evolving immutable-preview
   UTXO state (not a caller-supplied duplicate value/amount). Refuse missing
   outpoint or covenant-bearing record. Adapt the raw parsed fields and
   matched record into the actual earlier single-input context validator.
3. Invoke `kaspa.context_validation.validate_standard`: real isolation,
   absolute and relative locks, maturity, exact amount/fee/storage-mass
   commitment, supported script form, actual populated digest and public
   cryptographic signature verification. No caller-supplied verified
   object, prepared digest, or fee claim. Unsupported or failed rule
   returns the indexed underlying validator error.
4. Construct the accepted-state witness for this transaction from its
   **actual** decoded ID/full hash/wire, exact current UTXO input and
   computed fee. Invoke `kaspa.acceptedstate.replay` on a staging state
   for this row, which independently revalidates identity, exact entry,
   amounts/fee/mass, maturity and relative lock before the immutable
   transition. Future supported rows draw inputs from the evolving staged
   state. Detect duplicates within the supplied accepted order.
5. If all rows succeeded, invoke actual aggregate ordered accepted-state
   replay with the derived witness sequence and original base to produce
   its exact receipts, total masses/fees and reversible net diff. It
   independently applies/reverts the net diff; additionally compare
   aggregate final state to the per-row staging result. Return the preview
   only if both agree. No partial result escapes an error.

This is a hypothetical immutable result and reversible diff, not an
authoritative virtual UTXO set or authorization to broadcast any transaction.
The caller's asserted gates are not authenticated by this module. Bound:
32 preview transactions, 2 MiB aggregate wire plus prior structural,
state, touched-outpoint/receipt and signed DAA domain bounds. Block
wire normalization bound 128 tx/1 MiB canonical body/2 MiB raw body;
underlying queue capacity limits remain in force. General multiple
source-header contexts/accepted mergeset selection and full virtual-chain
ordering are outside this adapter.

## Evidence

- The pinned public Rust `check_signature_test` witness is reused exactly
  as already published, supplemented with independently derived committed
  storage mass 144 and synthetic later trusted context (source/POV
  DAA 32,023,768). Independent Python packs the canonical and structural
  wire bytes, verifies the original published signature via the earlier
  affine oracle, computes actual BLAKE2b transaction ID/full hash and
  expected state entries. The actual Blood contextual verifier succeeds
  on the unchanged signature, then the actual accepted-state replay
  consumes the precise 20,879,456,551 input and creates actual-ID ordinal
  outputs of 10,360,487,799 and 10,518,958,752. Fee 10,000,
  contextual storage 144, compute 2,036, transient 1,264. An unrelated
  fictional row remains; net diff reverses exactly to unchanged base.
  This is an offline existing upstream signature test with synthetic state,
  not a real current UTXO, newly signed transfer or complete block.
- Repeat the same valid fixture as a second row: first staging transaction
  checked, duplicate ID rejected, no new state is returned and original
  base remains unchanged. Wrong actual previous-output key from pinned
  incorrect-signature test rejects cryptographically. Explicit negative
  gate tests cover missing authoritative view/source order/source/coinbase
  context, missing actual UTXO, covenant, non-coinbase v1, unsupported
  multi-input and malformed wire. No invented signatures. Subrange
  selection rejects zero (coinbase), wrong order/duplicate/index.
- Two actual complete public TN10 block wire fixtures are independently
  serialized from the existing same-block source and checked against
  already verified canonical preimages and roots. Actual queued first
  block header isolation/proof succeeds, body accepted, actual predecessor
  context missing; UTXO replay is not attempted. Passing a different valid
  public body to its already-bound header is blocked. Structural invalid
  wire does not mutate queue; actual normalization and bound-body validator
  agree for the complete fixture.

Seven declarations run in all three compiler lanes. No full current block
acceptance, multi-input positive proofs, generated signatures, or
production-state claim are made. See VERIFICATION.md and fixture-manifest.json.

Reproduce with verified Blood 0.0.22 and native Clang 19.1.7:
```sh
python3 generate.py --check
export TMPDIR=/absolute/private/workspace-temp
bash test.sh
```
The runner stages exact prior source implementations, including byte-
identical copies of the existing canonical txcodec, header parser and
Merkle helpers (checked with cmp). To avoid duplicate namespaces and path
dependency aliases, uses one canonical copy and rewrites only temporary
manifests, plus the byte-identical compact target helper as previous
integrated modules do. Original files are unchanged.

## Remaining gates

Authenticated historical/pruning/cache/UTXO state, complete block
contextual admission, actual virtual selected-chain/mergeset acceptance
order, coinbase reward and subsidy witness acquisition/validation and
coinbase transition, full general scripts, public multi-input validation
handoff, version-1 and covenant authorization, source-header context across
multiple source blocks, sequence commitments, contextual commitment
verification and audited transactional persistence remain required. This
initial adapter explicitly does not automatically mark any block as fully
accepted or mutate a live status/UTXO database.

Pinned Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`:
- `consensus/src/pipeline/virtual_processor/utxo_validation.rs`: actual
  accepted merge-order, selected-parent coinbase, contextual validation and
  composed virtual UTXO diff;
- `consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs`:
  real UTXO, script, maturity/relative rules and public signature fixture;
- `consensus/src/processes/transaction_validator/tx_validation_in_header_context.rs`:
  absolute finality;
- `consensus/core/src/utxo/utxo_diff.rs`: spent outpoint removal and actual
  output identity/ordinal/POV score;
- `consensus/src/pipeline/body_processor/{processor,body_validation_in_context}.rs`:
  body predecessor, coinbase/accounting and header-context transitions.

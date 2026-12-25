# Ordered bounded accepted-past checkpoint chain replay (v0.10)

A pure offline sequence driver around the real Blood
`kaspa.replay_driver.replay`. It links each authenticated expected
prestate root to the **actual prior checked receipt's root and rows**,
performs real contextual standard-transaction and before/after MuHash
checks in every step, and returns one local aggregate replay/checkpoint
receipt only if every step succeeds. This is not a synchronized chain,
full Kaspa admission, selected-chain qualification, consensus root or
durable virtual state.

## Authority and correct state scope

Caller independently supplies trusted initial predecessor checkpoint
identity and UTXO MuHash, independently authenticated checkpoint path and
source roster, and each step's authenticated acceptance/source contexts,
authoritative UTXO state, independent successor root, and resolved source/
coinbase gates required by the previous driver. The API's explicit
global and per-step authority fields are **assertions of external trust**,
not cryptographic proof of a real chain. Missing authority is never
defaulted to true or derived from a valid signature.

This is a replay of *accepted-past non-coinbase standard subranges*.
A Kaspa candidate header's UTXO root commits accepted historical state
from its selected-parent-to-candidate context, not execution of its own
body. Neither candidate body replay to its own header root nor full
accepted mergeset identification is implied. Actual source block
membership, coinbase rewards/output transitions, sequence commitments,
pruning/finality/chain qualification and authenticated state must have
been separately established. Prior driver supports native v0 single-input
standard P2PK/P2PK-ECDSA subranges, not all general scripts, multiple
inputs or covenants.

## API and chaining

- `Step` contains independently expected predecessor checkpoint ID,
  successor checkpoint ID, before/after MuHash roots, common POV DAA,
  that step's ordered source contexts, exact separately authenticated
  accepted references and actual structural wire packets, plus
  prior-driver authority.
- `SourceLink` is a separate globally ordered authenticated reference
  binding each checkpoint to each source hash. `check_plan` matches
  the flattened actual source roster exactly, in order; rejects extra
  or missing source rows, reordering, duplicate source hash across
  steps, and duplicate accepted transaction ID across steps. This is
  a conservative bounded model forbidding reuse of one source across
  subranges; it does not derive real merge order from arbitrary hashes.
  The actual driver also checks each step's source membership assertion
  scope, non-coinbase slot order, actual wire decode/ID/full hash
  against independent accepted references before contextual validation.
- `replay(rows,initial_checkpoint,initial_root,steps,expected_sources,
  authority)` first checks independent initial authority and plan bounds.
  It constructs actual UTXO state and exact full MuHash with
  `kaspa.utxocommitment.from_rows` from the supplied initial prestate,
  rejects independent root mismatch, and holds an immutable private
  preview state.
- For each step, compare claimed predecessor checkpoint with the actual
  previous checkpoint, and separately claimed before root with the
  actual previous verified root. Require new nonsentinel checkpoint ID,
  no repeated checkpoint, and nondecreasing POV DAA within this
  checkpoint slice (local conservative rule, not a real chain proof).
  **Only the prior verified driver's actual after rows are given to
  the next driver.** There is no replacement prestate field from the
  caller on subsequent steps.
- The actual previous driver checks before root again, standard script
  signatures and contextual UTXO/fee/mass/finality, per-source context,
  accepted-state replay, exact independent full successor MuHash,
  and reversible state/net-diff. Require its returned before/after roots
  and count to agree with this step. Check actual after-row
  materialization against its own immutable state. Carry forward only
  that state, root and exact receipt; aggregate actual fee/mass/count using
  checked additions.
- After all steps, independently compose the original-to-final
  extensional net UTXO diff. Actual state apply/revert in both directions
  must reproduce the final and initial state; temporary created/spent
  outputs cancel. Only then create a private `Receipt` with complete
  checkpoint summaries and exact underlying driver receipts. On any
  failure no intermediate receipt or advanced state escapes. There is
  no live store mutation, status creation, or partial-success return.
- Read-only getters expose final root/checkpoint/state/rows, total fees
  and masses, aggregate net diff, checkpoint count, each checkpoint
  summary, exact per-driver receipt, and local chain receipt bytes/digest.

## Reproducible local checkpoint format

`receipt_bytes` has a local versioned deterministic layout (ten-byte
`BRCCHAIN01` magic):
- initial checkpoint/root and final checkpoint/root, each 32 bytes;
- count of ordered source links, each exact checkpoint and source hash;
- count of checkpoints, then for each: predecessor/current ID,
  actual before/after MuHash, POV u64; ordered source count/hashes;
  32-byte actual driver receipt digest; accepted count, fee and
  storage/compute/transient totals as u64;
- aggregate accepted count, fee and mass totals as u64.

All numeric format fields little endian. Digest is BLAKE2b-256 keyed with
literal local domain `BloodChainReplayV1`. Each driver receipt digest
binds its own precise state rows, roots, source contexts, actual
transaction IDs/full hashes and accounting in the prior local format.
Neither local digest replaces actual MuHash, header hash, KIP-21
sequence commitment, accepted ID commitment or network checkpoint proof.

Lab-only limits: at most 8 steps, 32 accepted transactions and 32 ordered
sources total, 2 MiB total input wire bytes and 8 MiB total encoded
driver receipts, plus prior driver/state/transaction bounds. Each step
has at least one accepted standard transaction; unsupported/empty subrange
refuses rather than fake progress. No pruning, reorg, networking,
persistent status or automated commitment.

## Strong linked public verification

Two **distinct original published Schnorr signatures** are from pinned
Rusty Kaspa's Go-reference corpus
`testing/integration/testdata/dags_for_json_tests/goref-1060-tx-265-blocks/blocks.json.gz`.
The independent generator reconstructs actual original complete previous-
output scripts/values and verifies original signatures using the already
verified independent affine public oracle.

- First source: fixed corpus row 207 transaction 1,
  txid `34986fc977b74dc859c830e39decb0e8d7887eace20dc6d8981dc192bcab0bdf`,
  consumes a real published fixture coinbase output from row 4, index 0
  (44,000,000,000 sompi). Outputs 22,000,000,000 and 21,999,999,999, fee 1.
- Second source: fixed corpus row 210 transaction 3,
  txid `36125430781b1c4399edb08f43482929278c8e25114e757c003908c4b193c7d4`,
  explicitly spends **first transaction output 0**, 22,000,000,000.
  Outputs 11,000,000,000 and 10,999,999,999, fee 1.

The original legacy corpus committed storage mass zero. We independently
derive and supplement current context mass commitments **68 and 135**.
Original signature bytes and transaction IDs remain exact and validate
in the synthetic later context; full transaction hashes change with the
supplemented mass. The manifest lists both original and supplemented full
hashes and actual original archive source-header identities. **Synthetic
source/checkpoint IDs, later trusted DAA/POV 88,658,000 then 88,658,002,
and synthetic initial state with unrelated untouched row are deliberate
lab witnesses; this is not replay of the unchanged historical source
body or proof of current-chain acceptance.** No signing, private keys,
live data, real funds or new nonce generation occurs.

Python uses the existing prior independent standard-library ChaCha20/
MuHash arithmetic definitions read-only and independently packs both
driver and chain receipt formats. It derives all three complete MuHash
roots and the exact chain receipt bytes and digests. Native actual
two-step chain verifies both real original signatures in one API call,
feeds the first step's actual after-row witness to the second, passes
all three independent roots, both driver receipt digests, both source
and checkpoint ordering fields, and the independent 818-byte local
chain receipt. Final aggregate fees 2, storage 203, compute 4,072,
transient 2,528; temporary first output 0 cancels from aggregate net
(final remove count 1 and add count 3). Applying/reverting this net
compares exactly to independent final/initial state.

Default pinned VM resource caveat: the unmodified full VM run attempted
the actual two-signature chain and refused the sole combined positive
test at the 64 MiB byte-work cap. The individual original public
signatures each pass actual single-checkpoint VM replay from independent
initial or midpoint witness. The subsequent final VM lane runs all
ten `vm …` named declarations with no cap change. These include separate
one-step actual signed positive checks and **real combined later-source
invalidations**: after genuine first step succeeds, the independent
second-source reference uses unchanged original signature with committed
mass deliberately changed from 135 to 136; actual contextual mass check
rejects, and no intermediate receipt escapes. A later wrong before
root, regressing POV and missing coinbase authority after first signature
also refuse whole chain. Checkpoint predecessor/root/source order,
duplicate transaction/source/checkpoint, authority and initial root
guards and an independent local multi-checkpoint format-only VM witness
are exercised. The format-only witness constructs a private expected
receipt from independently verified step digests to check serialization;
it is not a combined signed chain verification.

Native dev and release execute all eleven tests, including actual
combined positive. No positive full authenticated current source
chain/UTXO proof is claimed.

Run with official verified Blood 0.0.22 and native Clang 19.1.7:
```sh
python3 generate.py --check
export TMPDIR=/absolute/private/workspace-temp
bash test.sh
```
Source-only staging imports actual prior drivers/dependencies, checks
byte-identical duplicate helper copies and adjusts only temporary
dependency manifest aliases. Older package source remains unchanged.
The default-VM filter is explicit in test.sh; both native lanes are
full suite. See VERIFICATION.md and fixture-manifest.json.

Pinned primary sources: Rusty Kaspa v2.3.0
`2607c4629fe3eddad4e957247c6955358fc96e04`;
`consensus/src/pipeline/virtual_processor/utxo_validation.rs`,
`consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs`,
`consensus/core/src/utxo/utxo_diff.rs`,
`consensus/core/src/muhash.rs`,
`crypto/muhash/src/{lib,u3072}.rs`,
and the exact pinned original public corpus named above.

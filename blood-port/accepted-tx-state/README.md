# Ordered accepted-transaction UTXO replay

Blood 0.0.22 / Rusty Kaspa v2.3.0, offline only. This is a bounded **accepted
state transition** module, not a transaction authorization, admission,
script-execution, consensus ordering, subsidy, wallet, or network module.

## Upstream behavior and boundary

Exact pinned sources (relative to the supplied Kaspa checkout):

- `consensus/src/pipeline/virtual_processor/utxo_validation.rs`,
  `VirtualStateProcessor::calculate_utxo_state`: add the selected-parent
  coinbase, iterate consensus-ordered mergeset transactions, replay accepted
  entries into the composed virtual UTXO view at the POV DAA score, aggregate
  accepted non-coinbase fees. Skipping script checks on already validated
  selected-parent transactions is a specific trusted consensus optimization,
  not permission to accept arbitrary transactions.
- `consensus/core/src/utxo/utxo_diff.rs`, `UtxoDiff::add_transaction`:
  remove populated inputs; assign outputs the actual transaction ID and
  ordinal, value, script, contextual DAA score, coinbase flag, covenant ID.
  `remove_entry` and `add_entry` perform DAA-aware cancellation.
- `consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs`:
  maturity, input-total limit, output-total ≤ input-total, fee, contextual
  mass commitment equality, and relative sequence lock. The actual upstream
  path also validates covenant context and scripts.
- `consensus/core/src/constants.rs`: MAX_SOMPI, relative lock lower-32-bit
  mask, and high-bit disable.
- `consensus/core/src/mass/mod.rs`: contextual storage and noncontextual
  compute/transient mass. `consensus/core/src/config/{bps,constants,params}.rs`:
  100-second coinbase maturity (1000 DAA units at 10 BPS), byte mass 1,
  script byte mass 10, and configured storage parameter.
- `consensus/core/src/config/genesis.rs`: pinned public TN10 genesis
  transaction, as independently serialized in
  `../peer-block-body-transport/body/protoc_vectors.blood`.

The existing `kaspa.peerblockbody.decode_transaction` handles bounded
structural protobuf bytes and derives canonical ID and full hash with the
actual prior transaction hash codec (v0 and v1); this package does not
invent a second parser. It also calls the existing `kaspa.validation`,
`kaspa.mass`, and `kaspa.utxostate` packages without changing them.

## API

`Accepted {wire,id,full_hash,inputs,fee}` carries the caller-supplied
trusted validation/acceptance witness. The caller **must first perform all
required consensus validation externally to this module**, including script
authorization, covenant rules, absolute locktime, finality, coinbase
payload/subsidy, rules for the source block and contextual/header admission,
transaction sequence-commit semantics, and actual DAG/mergeset ordering.
The public struct merely transports that witness; by itself it does not
prove the transaction was authorized. This prevents presenting an offline
synthetic replay as a valid network spend.

`replay(base,accepted,context)`:

1. Bounds sequence length, raw bytes, touched rows, and retained receipt
   payload. Recomputes each ID and full hash via the actual parser and
   checks exactly against caller attestations. Calls existing transaction
   isolation validator on the decoded fields.
2. Requires every input's complete record (including script, version,
   amount, DAA, coinbase flag and covenant ID) to exactly match the current
   logical UTXO entry; refuses missing, repeated, conflicting or invalid
   entries. One selected-parent coinbase may be present, only first in an
   ordered sequence, or omitted if replaying a trusted subrange.
3. Checks coinbase maturity, relative sequence lock (low 32 bits unless
   disable bit 63 is set), sums within MAX_SOMPI, no overspend, exact
   declared fee and contextual mass commitment, and noncontextual mass.
   Uses checked arithmetic for realistic signed DAA domain and aggregate
   totals. Coinbase gets zero fee/storage/compute/transient as in the
   underlying checked formulas.
4. Builds UTXO additions from the actual transaction ID and ordinal at the
   supplied POV DAA score, and calls the immutable state transition. This
   permits output consumption later in an **externally validated sequence
   across merged source blocks**, not chained transactions within an
   individual block: source block structure and acceptance are the caller's
   responsibility.
5. Accumulates bounded per-transaction receipt diffs and accounting, then
   constructs an extensional net diff over touched outpoints (including
   cancellation of transient outputs). Independently applies net diff and
   reverts it using the prior state module; both must exactly match the
   sequential final/base state. Any refusal returns no partial mutation.

## Verification

```sh
mkdir -p /path/to/workspace-scratch/accepted-tx-tests
export TMPDIR=/path/to/workspace-scratch/accepted-tx-tests
python generate_fixtures.py
python run_tests.py /path/to/blood vm
# Configure verified LLVM 19 native toolchain / BLOOD_CC as necessary.
python run_tests.py /path/to/blood native
```

The test harness stages unchanged sibling dependency source bytes into a
temporary declared workspace, preserves their nested path dependency layout,
prints SHA-256, and performs only offline compilation/test/lint. The tests
use nine artificial fixture transactions with invented repeated-byte
outpoints and artificial scripts (no signing, keys, actual spends, live
requests or network data). `generate_fixtures.py` independently packs bytes,
computes v0 BLAKE2b with Python standard library, v1 public domain-key hashes
using the separate previously verified one-chunk Python BLAKE3 fixture
reference, and independently calculates integer mass expectations. 
`fixtures.json` records the public synthetic expected byte/hash/Mass oracle.
One additional read-only public static fixture is the pinned TN10 genesis
coinbase.

Final verification: **9/9 VM and 9/9 native tests passed**; compiler check and lint clean.

Tests verify complete expected final state and reversible net diff,
v0/v1 payload hashes and fee/mass totals, coinbase maturity exactly at its
threshold, relative lock boundary, no mutation on failure, byte/hash and
full previous-entry match, missing predecessor and duplicate transactions /
duplicate inputs, additional coinbase order, incorrect mass/fee, overspend,
malformed wire, collision, unrealistic DAA rejection, and generalized
multi-input mass with an existing wide covenant-bearing entry. The public
genesis fixture is a zero-output coinbase and adds no UTXO.

This is a **bounded prototype**, not an externally validated Kaspa node:

- Current upstream peer-body parser rejects covenant-bearing outputs; inputs
  can carry existing covenant metadata for storage-mass purposes, but
  authorization is external. Non-coinbase zero-output transactions are
  unsupported by the existing bounded storage-mass codec. No attempt to
  extend or loosen either prior module.
- Caps: 128 transactions, 2 MiB aggregate wire, 512 touched keys, 8 MiB
  witness/receipt payload limits, plus prior parser/state bounds (128
  inputs/outputs, 1024 UTXOs, 256 net side rows). These are lab limits, not
  consensus parameters. Scores outside the legitimate signed-domain DAA
  range or overflowing relative locks reject instead of emulating integer
  casts/wrap outside the supported domain.
- Aggregate mass totals are accounting for a supplied sequence, **not** a
  block-admission limit proof. Source blocks and acceptance witnesses must
  be proven separately. Exact external validation provenance/commitment,
  script/covenant authorization, source block grouping and order, subsidy,
  chain/state roots and MuHash, persistence integration and scale remain
  needed. Never use synthetic receipts as authority for real UTXO changes.

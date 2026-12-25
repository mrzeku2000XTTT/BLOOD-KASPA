# Original archive first-nonzero storage mass sequencing boundary

This is explicitly a partial archival continuity adapter, not a later full
consensus validation claim.

The actual public Custom450 archive contains its first nonzero contextual
transaction storage mass in row641, ordinal1 (mass2). Row645 accepts that
transaction along with original ordinary transactions from rows644,643,642.
The package uses the sealed earlier actual 320-row proof and the newly
verified historical_large transaction adapter. The caller supplies complete
public source641 and selected644 typed UTXO witnesses; they are independently
bound by native MuHash to the immutable original pinned header commitments.
This is **root-bound checkpoint evidence, not a native UTXO replay from 320
to 644**. Original row641 own signature and mass, and original child645
accepted source signatures/masses/fees/state roots and own transaction
are all checked by the actual historical_large adapter.

The adapter binds all 645 exact public archive source header identities,
original full body Merkle and canonical transactions, direct parent graph,
parent antichain, selected parent by declared accumulated work/hash order,
all-blue blue-score/work arithmetic, DAA-score recurrence, and declared
pruning reference's known ancestry. It recomputes the 325 original archived
KIP-21 sequence commitments from 321..645 using immutable generic lane
state derived from the already sealed earlier 320-row proof. The intervening
321..644 activity is the complete original public accepted-candidate roster
(audited independently, zero declines, each computed sequence matches the
pinned original header). **No native transaction authorization or accepted-state
continuity is claimed for those intervening blocks.** Original row645
activity comes from the accepted transaction proof and cross-checks all
source IDs, within-block ordinals, original full hashes and storage mass.
Original child reward outputs/scripts exactly checked against each source's
actual fees and archive 44,000,000,000-sompi subsidy.

This module does not check full GHOSTDAG coloring, indirect parent levels,
post-pruning processing state/candidate selection, DAA sampled difficulty,
PMT, or target-valid PoW beyond 320. It merely checks the known all-blue
archive score/work and DAA recurrence and declared pruning ancestor.
The original row645 still declares the genesis pruning point. The original
archive config explicitly skips PoW. No live peers, key material, mining,
new signatures, financial actions or persisted node admission. Unsupported
profiles and any non-original source identities fail closed.

Use kaspa.archive_mass_boundary.replay(seed,source,rows641,rows644),
proof_scope, original_spend, child_proof, frames, at, fees, rewards, earlier.
The scope is OriginalSkipPowSequenceAndRootBoundMassBoundaryOnly.

Source original archive SHA-256:
b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970.
Pinned source Rusty Kaspa 2.3.0 commit
2607c4629fe3eddad4e957247c6955358fc96e04.
generate.py --check computes independent original sequence references for all
645 headers, records 325 continuation expectations and repacks exact
original source bytes and prior independently generated public row witnesses.
If local dependency receipt JSONs were not materialized in a fresh checkout,
run the historical-transaction-replay-later/materialize.py and
historical-large-state-replay/materialize.py scripts first.
test.sh stages unchanged sibling sources offline. Blood 0.0.22, Clang 19.1.7,
filesystem-backed TMPDIR.

## Fresh public checkout

Restore the independently verified compressed reference fixtures before
regenerating or staging these tests:

```sh
python3 blood-port/historical-transaction-replay-later/materialize.py
python3 blood-port/historical-large-state-replay/materialize.py
```

These source-only checkpoints contain public archival data; existing
matching materialized files are preserved.

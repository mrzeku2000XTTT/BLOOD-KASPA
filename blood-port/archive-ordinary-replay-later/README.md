# Original archive branch replay through 320

This package composes earlier actual authenticated original public Custom450
archive replay through 221 with complete original context through 320,
generic immutable sequence state engine, and actual later transaction
adapter. It never accepts arbitrary UTXO lane witnesses. Caller supplies
complete exact original ordered prefix of 222..320 source header/body
witnesses plus verified Devnet genesis seed. Prior package replays source
rows 1..221, then this module recomputes all 221 prior sequence commitments
with the generic engine and checks earlier proof roots/selected-parent
receipts. Row220 and row221 complete typed states imported directly from that
verified proof and bound to actual original header UTXO root.

Every later source uses actual selected-parent branch, not previous
enumeration row. Actual accepted/declined candidates cross-bound to original
source body ID, full hash and ordinal. Child own signed ordinary transactions
validated by transaction adapter, not applied to own accepted-past root.
Every current coinbase payout checked against actual source fee subtotals,
historical custom reward and original miner scripts. General engine
reconstructs active-lane root, context, payload/activity roots and real
inactivity shortcut from its own selected ancestry. Every calculated UTXO
and sequence root compared to original child header.

API: kaspa.archive_ordinary_later.replay(seed,source), frames, at (222..320),
state_rows (220..320 present in proof), sequence_branch (0..320), earlier
(sealed previous proof). Proof is immutable, in-memory and offline.

Original archive deliberately skips PoW; header proofs evaluated in original
context, not asserted target-valid. Custom450 1 BPS, K20, DAA window32/min16,
PMT sample10/window27, maturity200, storage parameter10000, finality200,
pruning450, normalized Toccata/Crescendo at genesis. Not full network
consensus: no red/nonDAA later merge cases, arbitrary scripts/covenants,
pruning import, live peers, signing, mining, wallet operations or persistent
state. Outside exact roster/unsupported cases fail closed. Original ordinary
inputs are standard v0 signed P2PK contexts.

Original public source:
testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz
SHA256 b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970.
Upstream v2.3.0 commit 2607c4629fe3eddad4e957247c6955358fc96e04.

generate.py --check builds exact original source bytes and 99 later
root/sequence/reward expectations from independent archive context, later
transaction and generic sequencing reference receipts. test.sh stages
unchanged sibling sources, only temporary manifest name normalization.
Blood 0.0.22, Clang 19.1.7; use disk-backed TMPDIR.

## Fresh public checkout

Before regenerating fixtures, restore the dependency's exact deterministic
compressed public receipt (existing matching files are preserved):

```sh
python3 blood-port/historical-transaction-replay-later/materialize.py
```

This restores the original independently verified source receipt used by
the fixture generators. It is not a runtime dependency of the Blood engine.

# First original ordinary-signed transaction archival boundary

This Blood package integrates the actual independently verified extended
archive parent-state and child-header context work with the actual
historical standard transaction acceptance work. It verifies the exact
first ordinary signed transaction in the original Custom450 public
archive **row 212** and its later accepting child **row 214**, including
actual signed input, source coinbase acceptance, full MuHash, current
child coinbase fee/reward, and first two-active-lane sequence commitment.
This is not a synthetic later-context example: original archive UTXO
entries, DAA rules, inputs, storage mass, signatures, fee, roots and
original header/body source bytes are preserved unchanged.

**Explicit custom Devnet archival fixture only, skip-PoW=true.** The
pinned public archive has custom 1 BPS, K20, difficulty sample rate2,
DAA window32/min16, PMT sample rate10/window27, coinbase maturity200,
finality depth200, pruning depth450, storage parameter10000, deflation
from DAA0 and Crescendo activation0. Actual fixed proof computations of
all original headers in the prior replay and of child214 run with
original input bytes; the known proofs fail their declared target, as
expected for this explicit archive's skip-PoW configuration.
No nonces changed, generated or searched. This is neither default Devnet,
TN10, mainnet nor a complete consensus node or accepted live state.

Pinned Rusty Kaspa v2.3.0
`2607c4629fe3eddad4e957247c6955358fc96e04`; original source
`testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz`.
Reference rules:
- `consensus/src/pipeline/virtual_processor/utxo_validation.rs`:
  selected parent's accepted coinbase first, accepted noncoinbase
  mergeset transactions in source order at current POV DAA, per-source
  actual fees, expected child UTXO/header sequence commitment and child
  coinbase reward validation; own current-block ordinary transactions
  validated against that block's view, not inserted into its own root.
- `crypto/smt/src/lib.rs`, `crypto/smt/build.rs` and
  `crypto/smt/src/tree.rs`: MSB key bit order, collapsed single-leaf
  subtrees, sparse branch and height-specific empty hashes.
- `crypto/seq-commit` plus the previous exact sequencing primitive port:
  lane key/activity, lane tip, miner payload, activity/root/state and
  sequence commitment domains; actual context derived from selected
  parent timestamp and child's DAA/blue.
- Earlier native historical transaction acceptance package's actual
  pinned archive 200 maturity/10000 storage parameter and genuine
  standard v0 single-input Schnorr verification.

## Actual composition

Public `replay(seed,source,child)` accepts exact original archive source
rows1..212 and exact original row214 canonical header/full body protobuf
fixture. No externally synthesized UTXO rows, roots, nonce, DAA,
PMT, fee, ordinary verdict, lane witness or source-order Boolean enters
this function. Requires actual verified Devnet genesis bootstrap and
prior archive's fixed original identity roster.

1. Call unchanged prior
   `genesis_coinbase_archive.inspect_first_spend_context` on the whole
   prefix. This proves original header/body binding, actual GHOSTDAG,
   sampled DAA/PMT, work/levels, reward-only source histories, original
   212-block accepted-past MuHash/sequence commitments and complete
   materialized typed rows. First ordinary transaction is NOT yet
   applied or authorized by that predecessor module.
2. Call its actual `inspect_child_context` on original row214.
   Recompute complete relevant graph (row213 not an ancestor), verified
   ordered blues [212,211] with selected212, exact bits/DAA/PMT,
   actual proof digest/level, pruning/parent-level checks and sequence
   inactivity shortcut. Compare actual header and body identities.
3. Convert exact already-bound protobuf body bytes to canonical
   transaction hash preimages using existing decoder; bind the actual
   row212 original header/body and native-extracted complete row
   witness through `historical_tx.bind_source(.Custom450,...)`.
   Validate actual own source ordinary signature at its real DAA210,
   amount, coinbase maturity, sequence lock, original storage mass
   commitment, actual fee and noncontextual masses. Compare this
   bound-state witness to native sealed predecessor state.
4. Call actual `historical_tx.accept_child` with selected source212,
   complete merged body211, actual original child214. Verify exact
   actual accepted transaction identity/fullhash/real Schnorr digest,
   source ordinal, exact fee and spend witnesses match own-source
   validated signature. Its accepting output DAA is child212 rather
   than original source210. Verify typed state and full child
   UTXO commitment.
5. Independently apply actual source212 coinbase outputs (five, at
   accepting child DAA212) then actual accepted signed ordinary
   diff (remove one input, add two outputs) to the earlier sealed
   rolling MuHash commitment and compare full typed state/final
   header root against historical adapter. Independently reverse net
   diff and verify exact original state/root. No caller-provided
   projection accepted. Intermediate root after coinbase also recorded.
6. Validate actual child214 current coinbase payload and exact ordered
   reward vector from selected212 and merged211 source miner identities
   and scripts. Existing reward amount accounting receives real accepted
   per-source fees; custom archive subsidy schedule explicitly uses
   1 BPS, no default-network subsidy approximation. Actual child payouts
   44,000,000,001 and 44,000,000,000, selected source contributes
   exactly 1 sompi accepted fee. Verify actual subsidy, reserved
   subnetwork/version, exact miner payload encoding, zero lock/gas/
   mass/inputs, output script versions/bytes, no covenant.
7. Actual child accepted-past sequencing: previous only active
   coinbase lane proven by earlier prefix; update with selected
   source's coinbase activity index0; ordinary native lane first
   activation activity index1 anchors to actual parent sequence
   commitment. Compute both lane keys and actual activity hashes,
   tip updates and active leaves at child blue score213. Implement
   exact two-active-leaf sparse-Merkle node root: distinct MSB key
   divergence at bit3, domain-separated collapsed leaf subtree
   hashes, branch, shared-prefix ancestor branches with exact
   height-specific empty roots. Use actual source miner payload
   leaves in verified order, derived context, exact inactivity shortcut
   block row11 sequence hash, and existing state/sequence hash
   primitives. Compare actual header214
   `acceptedIdMerkleRoot` byte-for-byte. This is first two-lane
   transition, not arbitrary SMT persistence/expiry.
8. Validate the actual child214's own current ordinary spend against
   its own actual state with original Schnorr signature, fee and
   context. Do **not** apply it to the child accepted-past root.
   Return the private Proof only after all checks. Result accessors
   expose checked source spend, accepted child replay spend, child own
   (unapplied) verified spend, immutable initial/final state,
   intermediate/final roots, net diff, reward and complete
   sequencing record, scoped `CustomArchiveSkipPowOnly`.

No live peers, signatures/keys generated, mining, production profile,
state durability or network authorization. Earlier explicit archive
header bounds, first-spend script subset and no-conflict assumptions
remain; this implementation intentionally covers ONLY these immutable
row212/214 source bodies, no arbitrary child/declined transactions,
all script types, covenants, general two-plus-lane expiry, unknown
pruning or complete default-network admission. The independent
`two_lane_root` helper is reusable for verified two nonempty leaves,
not a full state/proof store.

## Reproduce

```sh
export TMPDIR=/path/to/disk-backed/workspace-scratch
mkdir -p "$TMPDIR"
python generate.py --check
# Official Blood 0.0.22, staged Clang 19, offline.
./test.sh
```

Runner stages actual prior source modules, byte-checks common
header/codec/coinbase implementations, changes only temporary manifests
for shared dependencies and does not edit prior packages. Native
tests run the actual full 212-block prefix and child context through
public APIs, actual original signed script verification, rolling MuHash,
reward and two-lane SMT. VM tests independently verify exact two-lane
root, full sequence calculation using independently generated original
child context fixture (explicit diagnostic, NOT fabricated actual
production block validation), and exact unsupported/mutated guard
refusals. Independent Python generator computes exact two-lane SMT and
sequence from actual archive public source data, reuses previous
independent roots, signature and context fixture records, and verifies
original body/header/payout data. See VERIFICATION.md.

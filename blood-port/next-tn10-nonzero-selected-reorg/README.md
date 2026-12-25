# Genuine nonzero historical selected-path reorganization 692 → 695

North Star: a complete native Blood Kaspa implementation, same protocol,
not a wrapper. This package prepares the next bounded source-exact
**nonzero** accepted-past and selected-chain transition; it is distinct
from the previous equal-root sibling switch and does not introduce
current authority or write storage.

Reference Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`. Immutable original
Custom450 Devnet archive
`b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`
has explicit original skip-PoW policy. No actual public TN10 peer or
current proof is claimed. The 695 header's sequence commitment is
reported as declared, **not newly verified**; the full new header,
KIP21/SMT/lane processing, adopted pruning point and current
authorization are absent. The bounded previous depth255 discrepancy
remains fail-closed, unchanged.

## Actual archive transition

Three distinct original selected steps: reverse old row692 back to
common row688, apply row691, then row695. Actual 695 includes old692 as
a nonselected merged source, with exact original all-blue source
ordering [691,693,694,692]. The four original competing siblings share
first-parent, level0 roster, height/DAA, work, past UTXO and sequence
roots; row691 has the greatest hash and is the original new selected
parent. The 695 declared blue score and DAA are 695/694. No replacement
of general GHOSTDAG, work validation or current header admission.

The independent original reconstruction reruns all 696 original past
roots and actual public signature/amount/mass checks for selected
source windows at 691,692,695. The original prior accepted state has
1164 canonical rows, the genuine new695 state has 1172. The relative
old reverse removes 10/adds4, the first selected forward step removes
4/adds10 (cancels the first reverse), 695 forward removes4/adds12:
the net is truly **4 removals/12 additions**, not an empty visual clone.
The selected-chain index changes from 234 to235 entries (highest
233→234) and yields 7 exact operations. Two genuinely added blocks,
691 then695, each contribute original acceptance data; 10 total
accepted IDs (including one selected coinbase in each) are read.
Removed 692 itself is never a removed-chain acceptance lookup; its
own tx is legitimately accepted in 695 as a merged source. New 695
own ordinary fee1 and coinbase are context checked, not applied
to its accepted-past root. Merged source ordinary fees total6,
actual payout amounts 44000000001, 44000000002, 44000000002,
44000000001 sompi.

## Native source composition

`review_nonzero(q,strong26,mid_admission,raw)` takes the existing opaque
native qualification and **strong** old/new transaction-qualified
reorg26. It requires a deterministic 6,144-byte original archive
extension (five exact block header/body preimages from 691 through695),
not arbitrary hash/count fields. The 691 Admission remains the actual
opaque rooted parent. The only source-stage roster expansion is exact
new 693,694,695 header IDs and 695 ordered source membership. The
generic existing `Admission.extend` independently executes the actual
695 historical accepted-past, own contextual transactions, amount,
mass and reward checks.

A source-only isolated overlay retains the two forward UTXO diffs
already computed in the previous private actual sibling proof;
no existing q26 source or public digest altered. The new wrapper
reconstructs actual 695 forward diff from checked Admission slots
and canonical original source transactions in exact source order,
with selected coinbase first and per-source accepted ordinary output
additions; no duplicate signature implementation. Reapply reverse and
both forward diffs to original materialized state and independently
check exact 1158/1164/1172 rows and MuHash roots at each boundary, then
apply composed nonzero net to original old state and match every new
canonical record. The actual selected-map planner and notification
plan are chained to original q26 index and added-block acceptance.

`NonzeroReceipt` is private; getters expose immutable report, old/new
canonical rows, net diff, new selected index and actual new Admission.
No physical/notification/current authority. A future state writer
must also require separately proven new header/sequence/lane and
actual persisted pre-state. This package does not broaden q26 archive
diagnostic storage permission. It refuses current-body-only inputs.

## Reference and source proofs

| exact binding | value |
|---|---|
| previous strong reorg26 | ee991dc924e5096a04270360561ff0588a69fd17687bd0329983672fd0f7c531 |
| extension SHA256 | f3208999e0297d7aa1e32eea35634dfa60b2f5c60ad3faa389afcb2a90591d95 |
| actual common 688 | e98ed753eb0a3c50c495b14017891c1bdc31fe8a2444259558142ad9f0b02c98 |
| actual old 692 | af2784b2fa5f17b3ec80a5e8950c180b637146727f9057d65adf7993737bbb15 |
| actual intermediate 691 | b221a50c0b328911a37f0b776dcae610db3bf3340922164b74c0e3e390d617a5 |
| actual new 695 | c490e1883e118a260ba4f9a761f6c237156d574199373125315837010d489eb8 |
| old/mid UTXO | e43a9b9d0da32c5c445b8b22ff56647b021c179ce2f1b6dff974a3b4fa45a022 |
| new UTXO | bc200127f74e8ffbda9d3567a8bdf380bdc04e5614cfed2d13512117be585812 |
| 695 forward/net diff | 59b40b09484b7c388a149a2d36634281182949e022dedc14de458baedb1c7e9f |
| old index | 934ffc9fa7a9ff3eecd04a86fcaa60077b2b381973e953c1188495c600ca2d92 |
| new index | 6185a19db8c32562e5500ae963b4bda1fd38e8cda741f948ef5e8f69d71524cf |
| new index plan | 1f1f8b3ac71eb085b1dc67bec1d9f64a92179f361225b3e35805886c9466bb51 |
| 695 Admission evidence | 9fbbab559d7193ee2f8687799e52e73bd58ce8071be454d8343cf69f98b56b22 |
| 2-added-block notification | 91d796a6720bcf1f1041dd0eaa1ff0e6b2fa035599861b6b88921277f1c78018 |
| 695 header sequence **declared only** | ca6d9bbabc8f098501efff6ebc2fb3c5db60bbcdc9f5f5c3b0d78ac98989bd9d |
| expected combined nonzero receipt | 69bce923940ac404c733e49be5c0e1176a89f4e5d6bfe1c938e7f43a47ff1820 |

The extracted **actual** pinned
`calculate_utxo_state_relatively`, `UtxoDiff::with_diff_in_place`,
DAA collection helpers execute with cached original diffs and isolated
in-memory reachability/status adapter; actual recorded read order
692,691,695 and actual DAA-aware result match the independently
reconstructed original row differences. Actual upstream
`calculate_chain_path`, `SelectedChainStore::apply_changes`,
`commit_virtual_state` run with original path and in-memory map/batch
recorders. The upstream notification emission block with two real
added-block acceptance records matches exact original IDs, ordinals and
order. These are compiled Rust reference comparisons, not a live
execution of a whole Kaspa daemon or physical state.

Clean source-only Blood check and zero lint are recorded. The
**new combined native wrapper execution has not been performed yet**;
one future coordinated native integration should execute it with
the true q26 strong receipt. Do not mislabel static checking,
independent original source computations, or previous native q26
as actual new native27 confirmation.

## Reproduction

```sh
python3 -B reference.py --repo "$BLOOD_PORT" --reference "$RUSTY_KASPA" --output ./extension.bin
python3 -B overlay.py "$ISOLATED_Q26_STAGE"
```

No downloads, network, keys, signer or remote/real state mutation.
Use the exact verified base q26 staging, then new overlay; it
mechanically retains the original diff payload and extends exact
archival roster, with unchanged existing original files.
Source manifests record dependencies; extension is deterministic
from immutable public source and need not be committed as binary.

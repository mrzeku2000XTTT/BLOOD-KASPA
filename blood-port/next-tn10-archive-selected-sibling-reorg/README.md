# Native archival selected-chain reorganization 26 (old692 → new691)

North Star: an independent native Blood node implementing the same
Kaspa protocol. This package composes the already independently verified
native25 opaque archive qualification with a **second old sibling
transaction-stage Admission**, then exposes exact old/new logical state
for the separate isolated historical COW storage diagnostic. No public
peer, real current node state mutation, wallet, mining, signer,
notification dispatch or current admission authority is created.

Pinned Rusty Kaspa v2.3.0
`2607c4629fe3eddad4e957247c6955358fc96e04`.
Original Custom450 immutable Devnet corpus SHA
`b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`.
It has explicit skip-PoW configuration and is not a genuine current
TN10 transcript. Parent 688, old sibling 692 and higher-hash new sibling
691 are original canonical block identities. Their equal work and
ranking are independently checked by the previous native qualification.
The earlier bounded depth255 uncertainty remains fail-closed, unchanged.

## Integrated scope

Only a source-stage overlay adds ten private fields to the existing
opaque Qualification and its unique successful constructor, retaining
its actual verified acceptance, diff, selected-index, sequence, logical
lane, branch, selected paths, original sibling body and rooted 1164-row
state. No changes to native25's original/frozen source or public
qualification digest. No duplicate historical DAG or transaction
execution in `review_reorg`: consume the already checked private
objects. Recompute exact prior and next logical identities; all caller
supplied prior state fields must match the hash-bound expected original
archive view. This input does not by itself claim the prior image was
persisted; storage must independently read and bind the active state.

Both sibling UTXO past commitments and every sorted actual UTXO field
match exactly (1164 rows). Parent state had 1158 rows. Each source
forward diff has 4 removals/10 additions; reversing old has 10
removals/4 additions, applying new has 4 removals/10 additions, final
net diff is empty. The distinct sibling own ordinary transactions do
not enter the accepted-past state. The 234 retained selected-chain
entries differ at index233, and the five exact logical map operations
are delete old reverse, delete old forward, write new reverse, write
new forward, then highest index; no fabricated UTXO change. Physical
storage must still write separate selected-chain/metadata images.

KIP21 sequence roots, lane root and six surviving branch values are
identical, but old/new lane versions (two each) and six physical branch
version identities belong to distinct original blocks at score691.
The old/new branch flush pin changes and cannot be replaced by a
same-root shortcut. Canonical archive prune cutoff490 remains a
read-only intent, with the pinned earlier two lane and six branch
deletion intents not executed by this package.

The new added block alone owns notification acceptance. Its four
source batches contain five accepted original transaction IDs and
ordinals, neither sibling's own IDs. Upstream emits the initial four
event types even if the UTXO diff is empty and only reads added-chain
acceptance when subscribed. The exact additional subscription filter
returns active full payload, active path-only payload or no event for
inactive subscription; no actual notifier is invoked. No virtual own
sequence or virtual own SMT write is inferred.

`review_reorg_with_old_admission` additionally consumes the genuine
old sibling's opaque Admission (same original rooted input, selected
parent and exact old body). It separately checks all actual old own
canonical transaction IDs/full hashes, fee, reward and ordered original
source rosters; compares every old Admission-derived UTXO record with
the retained new canonical state. Old own tx original version0 input
654 sompi, outputs 327+326, fee1; the old own coinbase and ordinary
are checked but not applied to the past. No old private keys or new
signatures are needed. The independent validation package executed the
actual old admission in VM and native. The strong receipt is distinct
from the base read-only accepted-past/body receipt.

## API

```
kaspa.archivequalify.reorg_prior(q) -> Result<ReorgState, ReorgError>
kaspa.archivequalify.reorg_old_block(q) -> ArchiveBlock
kaspa.archivequalify.review_reorg(q,before) -> Result<ReorgReceipt, ReorgError>
kaspa.archivequalify.review_reorg_with_old_admission(q,old_admission,before)
    -> Result<ReorgReceipt, ReorgError>
kaspa.archivequalify.reorg_report(receipt) -> ReorgReport
kaspa.archivequalify.reorg_old_index_rows(receipt) -> Vec<IndexRow>
kaspa.archivequalify.reorg_new_index_rows(receipt) -> Vec<IndexRow>
kaspa.archivequalify.reorg_utxo_rows(receipt) -> Vec<Record>
kaspa.archivequalify.reorg_current_authority(receipt) -> Err(Authority)
kaspa.archivequalify.review_current_reorg(current_wait) -> Err(Authority)
```

Receipt state is private. Base receipt has old own admission false;
strong receipt requires actual distinct old692 Admission and sets old
own admission true. Both keep current authorization, physical write
and notification dispatch allowed false. Separate archive-only
diagnostic COW storage uses the strong receipt; no writer implemented
here. A root-bearing but wrong tip, index, lane provenance, branch
version, scope, current wait or wrong old transaction admission must
refuse. Actual combined native execution is a shared native26 test,
not a separate claimed result from the static source checker.

| Binding | SHA256 |
|---|---|
| qualification source | 438f78a377f459062a3cc976dc602b32660f30b6bb120ac4b1b2a17ff077574c |
| q25 | 0d0f1c9162ea64f62fc45c9d9370fea026ca4450a0b40b1244ea2badd9a08007 |
| old sibling | af2784b2fa5f17b3ec80a5e8950c180b637146727f9057d65adf7993737bbb15 |
| new sibling | b221a50c0b328911a37f0b776dcae610db3bf3340922164b74c0e3e390d617a5 |
| common | e98ed753eb0a3c50c495b14017891c1bdc31fe8a2444259558142ad9f0b02c98 |
| shared past UTXO root | e43a9b9d0da32c5c445b8b22ff56647b021c179ce2f1b6dff974a3b4fa45a022 |
| shared sequence root | 3ad961c6af6bed2ba2d9e249d8af58e563722fcf6be1c02086f427376dae3349 |
| shared lane root | 51e1c60c17af49f2788346fae75f9c6a430b79746aebada5fdf41983f2258bbc |
| old index | 934ffc9fa7a9ff3eecd04a86fcaa60077b2b381973e953c1188495c600ca2d92 |
| new index | 9ad208d0dd935f293548fb9bfbbd835d3a0d6216991d5227a0db7cc0919ef2c1 |
| old branch version flush | 34b312dc6f844012a3194580e2c8eaf3711743e97c5d2323b8819770dd762c05 |
| new branch version flush | 5505509b244eaae9f42c18701b30bdaf156321fe143dc4a3ad9e25d23300ecf2 |
| old full state identity | 1d94c3d3fc9fee4a8493834766fa43f6d077e63eea4be350d747c7166d5ffb40 |
| new full state identity | af9dba5ff165184b3f4fae914f3da1472a9b18a33f5e87560d4e2ee2f3d7ea84 |
| exact index operation plan | 8c8a14d32e54d420722f894e29ca255ee5b52c63ffd5fc21c596d000acafd9d5 |
| full subscription event | 872980f87f2f08e66197985e6bd54d698e620ff152a273b10276185039c78012 |
| root no subscription | 753053a1d096f65c1ae4d421fbfd1c32475079c10ba52440586a93e1eaffe037 |
| base reorg receipt | 810c077db038c529df91d357bc56bad5bff829a22f4d818586297804a7bf7acd |
| old own admission evidence | 9e25be7cda23482be62cc46d340a73cf94d84efa3786a63c5ffb0df3b35c0299 |
| strong reorg receipt | ee991dc924e5096a04270360561ff0588a69fd17687bd0329983672fd0f7c531 |

## Verification and reproduction

Actual independent Rust 1.95 source extraction + execution in
isolated typed in-memory adapters: 52 archived path/index and commit
order cases, 7 root notification emission/acceptance order cases,
10 subscriber-filter cases (actual sibling and empty payload plus
inactive/non-chain controls). Both original KIP21 contexts pass exact
outer Rust routine, collector and resolver, and exact prior
physical branch/store/prune oracle reproduces both sibling flush
pins and six same surviving branch positions. Independent Python
old own original source body ID/full hashes and fee amounts bind
expected old Admission digest. Exact reference replay is recorded in
`reference-results.txt`. Source-only Blood 0.0.22 check and lint
zero findings in `source-check.txt`. Actual old Admission separate
verified package `next-tn10-archive-sibling-admission-review`.

```sh
python3 -B reference.py --repo "$BLOOD_PORT" --reference "$RUSTY_KASPA"
python3 -B overlay.py "$ISOLATED_NATIVE26_STAGE"
```

Overlay must be used only after a verified q25 stage, recognizes
its exact qualification source hash, mechanically retains already
computed opaque receipt state, adds explicit body/transaction codec
dependencies, and installs the new source. It does not change
the original q25 tree, clone/download dependencies, modify project
branch, write storage, or perform a second native integration build.
The runtime worker runs shared combined26 and independent COW/restart
tests. All source pins and exact receipts are frozen below.

# TN10 virtual sequence and accepted notification bridge

**North Star:** same independent Kaspa protocol in native Blood, not a
reference runtime wrapper. This is bounded, read-only consensus
composition. No current virtual state is committed and no notification
is actually dispatched.

## Missing integration addressed

The pinned Rusty Kaspa v2.3.0 reference at
`2607c4629fe3eddad4e957247c6955358fc96e04` first calculates and commits
the full virtual state, signals the pruning processor, then emits four
notifications (new block template, UTXO changes, sink blue score,
virtual DAA). Only with a virtual-chain subscription does it read
acceptance data for each **added** chain hash in added-chain order and
emit `VirtualChainChanged`. Each accepted transaction is identified by
its original source block and original source ordinal, not the chain
block's own body or a global sorted transaction ID list.

The exact original Rust notification emission block, notification
constructor and acceptance structs execute in the isolated Rust oracle.
Seven cases: genuine archived sibling reorg with and without
subscription, two artificial order controls using real original
identities, remove-only and two empty path variants. The latter are
diagnostic projection inputs, not consensus chain transitions.
Actual in-memory acceptance retrieval and event order are compared
byte-for-byte to Python and Blood preview outputs. A separate source
ordering check confirms the actual virtual commit call precedes
notification; no actual database, pruning signal, subscriber, RPC or
delivery is exercised. Missing, swapped, duplicate or malformed
acceptance data refuses for subscribed previews; without subscription
the actual reference performs no acceptance reads.

`kaspa.virtualseq.preview` is a diagnostic bounded projection,
128 chain hashes, 64 source blocks per added item, 128 tx entries per
source, 2048 accepted entries per added item. Its event classes are
logical order markers only; they do not contain unverified state
values and do not certify successful virtual update. Disabled
subscription excludes all acceptance records from the projection.

## Genuine archived composition

`review_archive` consumes existing private reorg `JournalPlan` and
private virtual-acceptance `ArchiveReceipt`. It calls the existing
`tn10_seq_context.review_custom691` *inside* the bridge to freshly
validate original 71-header selected path, complete compact
root-bound parent KIP21 lane witness, exact original parent UTXO
1158 rows, accepted source bodies and signatures, original child
UTXO/sequence, and both updated lane tips. It never consumes a
caller-supplied forgeable public sequence receipt.

The prior journal/relative-diff review binds original siblings 692
and 691 to the same parent688, same accepted source order, exact
canonical header identities and original UTXO roots; the new bridge
checks both canonical original sibling header and body Merkle identity,
all parent levels, selected parent, DAA and blue score/work, declared
root and actual sequence commitment. Both siblings have the same
accepted source context (parent timestamp, DAA690, blue691), despite
distinct candidate timestamps/hashes. Recomputing the actual new
compact sequence also binds the old sibling because the previous
opaque diff/acceptance proof establishes exact same canonical source
roster and results. The independent Rust oracle runs the exact
outer `compute_seq_commit` method on both original contexts; its
actual collected payload/activity leaves and lane resolution are
checked against the previous independent Python compact root
reconstruction. The read-bounds/cutoff and root provider are adapters
for a complete known archive witness; the final Rust build adapter
checks parent metadata, payloads, updated tips and original root, and
runs actual reference hash composition; not the persistent Rust SMT
processor. Blood performs the actual compact lane rebuild. The
original archived history's 691 sequence commitments are mathematically
reconstructed by the exact pinned prior independent generator. This
is original Go-reference Custom450 Devnet with skip-PoW, not current
TN10 validation or a full native acceptance replay of all those rows.

Original sources [688,690,687,689], exact source-local accepted ordinals
[0,1],[1],[1],[1], global activity indexes [0,1,2,3,4]. Selected parent
coinbase included; other merged coinbases and either sibling's own
body excluded. The added-chain notification preview includes only
row691 and its four accepted source records, five accepted IDs, one
acceptance-store read, and removed row692. Both siblings commit equal
root and sequence but selected index still changes.

* Parent sequence: `55e84c3e871ff346b8172cdcc71db556e1f0951e7842ce93add08d8dfb0b8ca1`
* Both sibling sequence: `3ad961c6af6bed2ba2d9e249d8af58e563722fcf6be1c02086f427376dae3349`
* Child active lanes: `51e1c60c17af49f2788346fae75f9c6a430b79746aebada5fdf41983f2258bbc`
* Child activity root: `3d6f87caeebb7df53b0c78993824023b1f681c065e8d0d20230fb896304baa37`
* Prior logical journal: `4bc7c17def498f7e71113ced01e7f861e3961489ea4f8dd17a53a4c3d1ee151b`
* Notification projection: `872980f87f2f08e66197985e6bd54d698e620ff152a273b10276185039c78012`
* New archive binding: `c58d779cc5a2aef0cb7ba08d21542beb7fa56191074b2401335fde55b305f9a4`

Crucial missing authority: the *virtual block's own* sequence is
calculated one layer beyond selected sink, from new virtual
GHOSTDAG, actual virtual DAA/PMT, accepted mergeset and selected-root
context. The virtual's SMT build is ephemeral; only chain blocks'
SMT state is persisted. A selected sink header sequence is **not**
the new virtual sequence. The bridge marks `virtual_own_sequence=None`,
no SMT persistence, notification dispatch or commit permission,
including the genuine archived sibling case. This module does not
duplicate earlier pure KIP21 transition or durable journal code.

## Current canonical evidence

`kaspa.virtualseqcurrent.review` consumes the earlier opaque current
journal refusal. All four current candidate identities with exact
source/generation and missing authenticated parent statuses remain
blocked. No authenticated selected sequence, root, accepted
notification, virtual own sequence, SMT write or commit is granted.
Current refusal receipt: `db76b0e85f04c7603491868102b3fcc1acada4aa2a5d3bcc25af85d7dc98b48b`.
The historical physical capture is not a new disk observation after
the cloud reset; the unchanged original public source and exact
previous native receipts regenerate canonical evidence. No fabricated
accepted context and no current state mutation.

## Reproduce

Measured: notification projection VM 2/2 and native 2/2, full archival bridge native 1/1, current refusal native 1/1, all compiler and lint checks clean.

Blood 0.0.22, Rust 1.95.0, Clang/LLD, protoc; pinned earlier adjacent
modules and hydrated original public records. No Rust/Python runtime
dependency in the Blood source. All test stages are source-only
temporary workspaces; production prior modules remain unchanged.

```sh
BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 \
python3 -B blood-port/next-tn10-virtual-sequence-commit-review/verify.py \
 --repo /path/to/BLOOD-KASPA/blood-port \
 --reference /path/to/pinned-rusty-kaspa \
 --hydrated /path/to/hydrated/blood-port \
 --rustc /path/to/rustc --part all
```

`notify`, `archive`, `current` stages can run separately. Generated
source logs describe regenerated earlier input receipts, not newly
executed all ancillary older tests. Exact compiled real method
results and actual engine execution results are retained in the
verification logs. No public peers, keys, signing, funds, mining,
mainnet, live state or remote changes.

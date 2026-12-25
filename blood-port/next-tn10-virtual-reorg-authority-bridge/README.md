# TN10 virtual reorg authority bridge (bounded read-only)

**North Star:** independently running Kaspa in Blood, not Rust wrapper,
new chain or fixture-only node. This implementation is one small
composition step; no current consensus admission or persistent writes.

## Exact reference and scope

Pinned official Rusty Kaspa v2.3.0, commit
`2607c4629fe3eddad4e957247c6955358fc96e04`.
The executable Rust oracle extracts actual
`DagTraversalManager::calculate_chain_path`,
`DbSelectedChainStore::apply_changes`, and
`VirtualProcessor::commit_virtual_state` bodies. Only the reachability
receiver syntax is adapted; selected-parent iterator, logical maps and
batch/lock operations are isolated in-memory adapters, not RocksDB or
virtual-state consensus. The original upstream methods execute against
those adapters and output exact logical operation ordering, selected
indices, remove/add lists, and state marker ordering. No public peer.

`index.blood` opens bounded, exact forward/reverse contiguous logical
maps; rejects mismatched reverse entries, duplicate hashes, stale
suffix/removal/re-add, malformed paths and overflow. It generates both
logical index-map deletes and inserts in the pinned order, then the
highest-index update. It never writes anything. 1024 rows max is an
explicit lab bound. The first index can be nonzero for a bounded tail;
diagnostic input maps alone cannot authorize a consensus commit.

The independent fixture generator verifies **all 693 original headers**
through original archive row692 by the canonical header hash, computes
selected-parent ordering from original direct parents' declared
cumulative work and hash, and creates reference-selected chains from
genesis. 52 compiled Rust cases use the real original archive graph
(including truncated paths, no-op paths, both traversal directions).
51 short suffix cases execute in both Blood VM and native, independently
comparing exact index pins, common, final map and every ordered operation.
The separate full 234-row archive scenario executes natively. This is
original Go-reference Devnet Custom450 archive with skip-PoW scope,
not authentic TN10 proof-of-work or present network authority. The
declared work and exact reference archive roster are pinned, not a
standalone revalidation of all 693 blocks' consensus.

## Real archived atomic plan

`archive_plan(prior: kaspa.virtualdiff.ArchiveReceipt, index: IndexState,
expected) -> JournalPlan` reuses the prior opaque native accepted-diff
proof (not detached booleans or synthetic roots). The prior source
re-executes rooted original archive states (parent row688 and siblings
692/691), exact accepted ordinal/ID/full-hash and DAA-aware UTXO changes.
The original chain index from genesis has 234 rows with highest index
233. Old and new sibling state roots are identical and the net UTXO diff
is empty, but the selected-chain suffix changes. Both exact before/after
index pins are hard-pinned from original reference evidence. The
logical plan binds the prior acceptance and diff digests, archive SHA,
common, old/new tips, roots, net diff, before/after index, exact ordered
index operations and pinned Rust method source hashes.

* Old row692 `af2784b2fa5f17b3ec80a5e8950c180b637146727f9057d65adf7993737bbb15`
* New row691 `b221a50c0b328911a37f0b776dcae610db3bf3340922164b74c0e3e390d617a5`
* Common row688 `e98ed753eb0a3c50c495b14017891c1bdc31fe8a2444259558142ad9f0b02c98`
* Equal old/new root `e43a9b9d0da32c5c445b8b22ff56647b021c179ce2f1b6dff974a3b4fa45a022`
* Empty net diff pin `0f2152603cb398aeeab6f1689819b6d0da946fd16815cb2b83c217d4129671f3`
* Old index pin `934ffc9fa7a9ff3eecd04a86fcaa60077b2b381973e953c1188495c600ca2d92`
* New index pin `9ad208d0dd935f293548fb9bfbbd835d3a0d6216991d5227a0db7cc0919ef2c1`
* Index operation plan `8c8a14d32e54d420722f894e29ca255ee5b52c63ffd5fc21c596d000acafd9d5`
* Opaque journal-plan receipt `4bc7c17def498f7e71113ced01e7f861e3961489ea4f8dd17a53a4c3d1ee151b`.

Exactly five index-map operations: delete old reverse and forward,
write new reverse and forward, update highest index. All index values
233. The logical batch marker sequence mirrors Rust:
UTXO diff, virtual-state marker, selected index, flush **intent only**.
It is not actual RocksDB key serialization, full virtual-state body,
journal append, flush, crash recovery, pruning or accepted current state.
Physical journal work belongs to separately verified storage lanes.
The source exposes no write function and `current_authority` always
refuses even a valid archival plan.

## Current refusal

`kaspa.virtualreorgcurrent.review` uses the opaque exact previous
current virtual-diff refusal receipt. All 24 real fixed-nonce TN10
header identities and the original four body roles (23 own transaction
IDs) are reconstructed through prior native evidence. Neither the
authenticated predecessor/successor root nor accepted-past diff nor
required parent statuses is available. Four candidate IDs, exact
source and generation and missing status counts are bound. There are
zero authorized journal actions; no current authority. Receipt
`8ecbc17562e3ec2318bbbaa6ba6e6666eace7666a04cea1d112daa8e8a08b4b1`.
The physical capture was not re-observed after the cloud reset:
unchanged original source and recovered prior receipt generate the same
canonical evidence. No current state or disk mutation.

## Verification and reproducing

Blood 0.0.22 with native Clang/LLD; Rust 1.95.0. The negative initial
VM test found an overflow at `u64::MAX` due to arithmetic grouping,
fixed before final runs. The original negative transcript is retained,
not counted as a successful run. Source pins include inherited exact
prior dependencies and the actual new Rust methods; no runtime
dependency on the Rust oracle or Python fixture generator.

```sh
BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 \
python3 -B blood-port/next-tn10-virtual-reorg-authority-bridge/verify.py \
 --repo /path/to/BLOOD-KASPA/blood-port \
 --reference /path/to/pinned-rusty-kaspa \
 --hydrated /path/to/hydrated/blood-port \
 --rustc /path/to/rustc --part all
```

Use exact previously verified adjacent directories. The index, archive
and current tests can run independently. Generated source stages are
temporary and isolated, prior source unchanged. The current stage's
prior generator logs describe regenerated source evidence, not fresh
execution of every ancillary earlier test.

# Trusted-data consumer: independent archived metadata and body review

This is a bounded, read-only step toward native Kaspa pruning-proof apply.
It consumes the **same V11 metadata and trusted-entry inner protobuf bytes**
as the existing acquired transport, but tests reconstructed data from
the original public Go-reference archive, not a current peer capture.
There is **no public dial, current import, authenticated current proof,
consensus storage mutation, signing or spending**.

## Source and scope

Rusty Kaspa v2.3.0, commit
`2607c4629fe3eddad4e957247c6955358fc96e04`:
- `protocol/p2p/src/convert/model/trusted.rs`:
  `TrustedDataPackage::build_trusted_subdag`, stable header-work sort,
  missing metadata, pruning unknown merge-set references, selected-parent
  strict work and missing-parent ORIGIN mapping.
- `consensus/src/processes/pruning_proof/apply.rs`:
  `verify_and_build_chain_segment_map`, strict seqcommit cutoff with
  selected parent's context score, required known direct first parent;
  actual anti-future/anticone body sanity loop before store population.
- `consensus/src/processes/ghostdag/protocol.rs`:
  true selected-parent rank and full `ghostdag_from_mergeset` with
  `check_blue_candidate` and inherited sparse blue anticone sizes.
- `consensus/src/model/stores/ghostdag.rs`: exact new-selected-parent,
  add-blue, add-red and final score/work methods; ordering from
  `consensus/src/processes/ghostdag/ordering.rs`; threshold from
  `seq_commit_accessor.rs`.

The source data is the exact original
`testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz`,
sha256 `b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`.
This **CustomPruning Devnet archive skips PoW**; K=20, F=200, source window
settings differ from TN10. Its two immutable prefixes contain actual
canonical header hash/blue work/score/context and original transaction
bodies. Source pin verification and exhaustive complete-graph coloring
are reused from `archive-ancestry-authority`, and roster membership/
source roles from `next-tn10-trusted-data-boundary`. The prior producer
has not been duplicated. Real acquired TN10 framing remains a separate
stage: `next-tn10-trusted-inbound-framing`. No proof pin is fabricated.

## Actual Blood consumer

`consume_archive_trusted` takes a verified, non-publicly-constructible
archive, requested original hash, expected exact archive pin, raw metadata
chunks and raw trusted entries. It independently reconstructs the expected
roster from that archive (no peer-selected authority), then:
1. Reuses unchanged actual `trustedwire.decode_metadata` and
   `decode_entry`: canonical header hash/preimage, exact protobuf bounds
   and full body transaction Merkle verification. V11 metadata must have
   exactly the required original header set, no duplicate or missing row.
2. Before filtering can hide a wrong raw claim, verifies header score/work,
   actual selected parent, ordered blue/red vectors, and the exact sparse
   per-block GHOSTDAG blue anticone-size map against independently verified
   complete original ancestry. The map comprises the selected parent/new
   blues and inherited peers whose sizes changed, not every blue-past row.
3. Requires original point first and full required anticone bodies in
   source order; every declared body is cryptographically linked by
   the decoded transaction hash Merkle root to the archive's canonical
   header. Requires exact header-only tail, including no full-body
   substitution or body/tail crossover. This is stricter than a generic
   semi-trusted peer consumer, because we have the complete pinned archive.
4. Checks source anti-future and required anticone body roles. Computes
   the exact selected-chain seed mapping at the strict F threshold, rejects
   missing/incorrect first-parent context. The full archive's verified
   parent selection supplies an additional independent check on the
   upstream chain-qualification assumption.
5. Reuses previous unmodified private `trustedwire.build` through
   `project_archive_only`. The scoped wrapper only returns its structural
   Review, explicitly supplies **false** independently_authenticated and
   never calls Session start or authorization. Checks each resulting linked
   retained row against locally expected filtered blue/red order and size
   map, canonical body/header flag, selected fallback, stable work order
   and exact aggregate pruned-reference/fallback counts.
6. Returns only an opaque historical `ArchiveConsumerReview`; the
   current-consumer authority method **always refuses**. No historical
   selected chain or skip-PoW fixture is promoted to current TN10.

Local bounded subset: ≤128 metadata chunks / entries, ≤2MiB total raw
payload, actual prior decoder caps (128 metadata rows, bounded full body
transactions); no legacy standalone ghost metadata in this scope. Peer
stream completeness/credit/time is owned by the separate acquisition
framing stage. Complete current proof, authenticated current history,
trusted-data context and UTXO authority are still required to progress.
No claim of general pruning-proof verification, full script/transaction
state validation, modern current parameters, header-level PoW proof,
or actual Rust DB apply is made.

## Independent verification

`verify.py` pins the exact producer helper, public original archive,
original body source receipt and upstream source bytes. It stages exact
previous Blood wire, projection and archive components, with the identical
header parser deduplicated; `source-ledger.json` pins all staged dependency
files. Independent Python derives ancestry and sparse-map expectations
from original archive data; compiled **unmodified Rust method bodies**
rebuild GHOSTDAG from actual original parent links, compare every score,
work, selected parent, merge vector and size map, then process the same
roster through the upstream consumer/chain/body checks. Standard immutable
store doubles replace production RocksDB and adapter work values derive
from exact target division of the original bits, range-checked u64 in
this archive only. Header wire bytes produced by pinned official proto
schema via protoc. Body transaction wire bytes from the previously pinned
original body receipt, matching each actual original header hash/preimage.
No synthetic transaction, forged body or fake proof used for positive cases.

Run with Blood 0.0.22 and native LLVM 19 toolchain available, offline:
```sh
python -B verify.py --rust-root /path/to/pinned/rusty-kaspa --rustc /path/to/rustc --blood /path/to/blood --engine both
```

Check and lint run on actual staged composition. Large VM original 25
row point18 with 20 metadata and five bodies exceeded its 64 MiB byte cap
(see `vm-cap-receipt.txt`); retain this limit honestly. Reduced VM point1
uses the **same authentic complete 25-row archive**, not synthetic graph.

## Results

| Engine | Original rows / point | Metadata / full bodies / header-only tail | Exact chain edges | Raw sparse sizes | Pruned references / selected fallback |
|---|---|---|---:|---:|---:|
| VM | 25 / 1 | 4 / 4 / 1 | 1 | 4 | 8 / 4 |
| Native | 221 / 206 | 77 / 7 / 43 | 67 | 315 | 54 / 4 |
| Native | 221 / 220 | 70 / 5 / 43 | 66 | 260 | 18 / 2 |

Original large raw reconstructed payloads are 81,920 bytes (206) and
74,838 bytes (220); reduced VM 2,865 bytes. Actual Blood VM **12/12**;
native **15/15**, check passed, zero lint. Native point206 runs all 12
negative controls; point220 runs positive and substituted-pin negative
only (the earlier log describes 12 *available* counterexamples, not 12
executed point220 tests). VM point1 runs 11 negative controls. Negative
raw claims include selected parent substitution, blue score/work
mismatch, false retained classifications, wrong sparse-size count,
missing/duplicate metadata, body order/absence/transaction-root
mismatch, tail order when available, and wrong source pin.
Compiled Rust further refuses missing package metadata, selected
non-decreasing work, missing selected-chain header, unexpected tail,
missing anticone body and future block when present. The stricter
archive comparison intentionally rejects more claims than generic
semi-trusted wire projection, especially mutations of blue/red/size
metadata that upstream legacy filtering could otherwise hide.

The historical review receipt binds the exact pinned source roster and
point; it is not a byte-for-byte durable transcript commitment. Any
subsequent local durable integration must replay this check on the exact
stored raw payloads (or bind a separately verified full transcript
digest), and still must not convert the historical review into current
proof or adoption authority.

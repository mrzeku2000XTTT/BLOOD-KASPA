# Durable generation-pinned archival block metadata index (private cache)

Additive native Blood 0.0.22 block-ID metadata cache, **not** a new consensus
database or current block admission system. It uses the already verified
actual scope6 joint archival selected-chain/UTXO store and the distinct
read-only ColdArchiveProof from `archive-dynamic-joint-cold-reader`.
Actual source is the original Custom450 Devnet skip-PoW archive; every request
revalidates the exact prior recorded 157-file candidate evidence, independently
pinned local211 bodies + row319-only companion, all original 321 chronological
block contexts, and the selected joint generation's physical chain/state
proof. It never issues live `Acquired`, trusts a caller-supplied block status
or publishes the actual joint pointer. Original candidate, scope6 state and
actual restart journals are read-only.

## Distinguish contexts from recorded candidates

Metadata is explicitly **archive context verified** by the original complete
bounded native replay. This does not mean current consensus UTXO-valid,
selected, spendable or final. For each original block ID store:

- original source row, canonical header and original body wire SHA-256,
  declared Merkle/UTXO/sequence roots, timestamp, DAA score, blue score/work,
  bits, selected parent row/ID, direct parent IDs, original transaction count;
- source origin: `original-local-prefix` (0..211 including genesis),
  `recorded-remote-body` (the 108 remote original bodies), or
  `independent-local-complement` (row319, **not received**);
- scope-relative status derived from the actual physical selected map and
  exact typed original direct-parent DAG closure of the requested anchor:
  `selected-archive` (actual selected height), `anchor-past-nonselected-archive`
  (other ancestors), `verified-archive-outside-anchor` (verified original
  context, outside this anchor; no selected height). The kept complete
  state snapshot and merge-metadata availability flags are separate facts.
- explicit `candidateOnly=false`, `archiveContextVerified=true`,
  `currentAdmission=false`, `currentSpendabilityKnown=false`.

The separate `candidate` lookup uses the existing recorded-only candidate
journal including any actual partial process-restart prefix. It exposes
only remote missing header roster, the exact canonical received header
digest and optional **recorded BlockMessage** digest, with
`candidateOnly=true`, `archiveContextVerified=false`, no selected height
claim and no current admission. Thus a header-only candidate, a
structurally checked recorded body, and an actual archived body/context
validated entry cannot be mistaken for one another. The full recorded
108-body candidate still does not authorize archived context before a
complete independent original cold proof. The recorded-only type cannot
be used to construct a metadata plan.

## Existing joint generation controls visibility

All 321 original metadata rows sorted by raw ID are partitioned by the
high nibble of the hash into 16 pages. Each content-addressed page encodes
`KBDMPAG1` magic8, slot1, LE u16 row count, length-prefixed canonical rows,
and trailing SHA-256. Each row starts with raw ID32; original row and
selected parent row8 (all-ones sentinel absent), six 32-byte identifiers/
header/body/declared roots (selected parent, header digest, body digest,
Merkle, UTXO, sequence); timestamp/DAA/blue scores LE8 each; bits LE4; blue
work fixed24 big-endian; selected height LE8 (all-ones sentinel absent);
origin1, relative status1, state-available1, merge-available1, tx count
LE u16, parent count LE u16, direct-parent hashes. Exact canonical row
decoder rejects noncanonical flags, wrong lengths, duplicate/order,
missing parent and invalid selected status. At most 321 records, 128
direct parents per row, 262,144 bytes per page.

A 900-byte `KBDMCAT1` immutable manifest includes revision/anchor row,
anchor ID, existing joint/state/checkpoint/proof/source/path pins, six
LE u16 counts (total, selected, other past, outside, recorded origin,
complete state snapshots), 16 page descriptors (count LE2, digest32,
length LE4) and trailing SHA-256. The manifest filename is keyed to the
**already committed joint-generation digest**; its whole independently
rederived SHA-256 is required as a separate catalog pin. Plan and reader
cannot choose a different active joint generation. Native publication of
the cache writes missing immutable page objects using stable writes,
verifies exact bytes, rechecks original joint/candidate evidence, then
writes the immutable manifest. There is **no second active pointer**.
The cache can be missing or staged (in which case the requested catalog
refuses); any prior bound catalog continues to be derived from the
actual requested historical joint generation.

| Actual archive anchor | Selected | Other anchor past | Outside | Catalog pin |
| --- | ---: | ---: | ---: | --- |
| 211 rev0 | 69 | 139 | 113 | `24380fe06fe96b7e33d81f3b66d305471e5fa5ef295f32078a062047d093c0af` |
| 320 rev1 | 109 | 211 | 1 | `7ee21470a478ebe9cb96fd3e465ec31599eaf00e1fba563df1e9d581190dfff2` |
| 211 rev2 inverse | 69 | 139 | 113 | `7f10916244c35aca57b5a82e523cc818b084c3be1ce23fdce2388db289a0c73e` |

Only row319 is outside the high320 past; 40 original selected path
entries disappear across the deliberate inverse. The inverse exactly
reuses all 16 low metadata page bytes, but binds an independent new
scope6 joint manifest identity. Historical high retains its original
full catalog. Final cache therefore contains 32 unique immutable page
objects and 3 immutable manifests = 35 files. This is a deliberate
historical inverse test, not observed live chain reorganization.

## CLI

Supply a canonical absolute **private lab** cache directory with own
basename beginning `block-catalog-lab-`. The candidate and joint inputs
are read-only prefixes, separate from this cache. Exact known input pins
come from independent original-source oracle/previous actual receipts:

```sh
# query.json: [["status"], ["height", 108], ["page", 0, 128]]
python make_query.py --candidate 5b93c11b8e8a1271620254bb55d7b0d04be49321e9a28ee771e06d61302accce \
 --active f208ed0d474ddf306c5d0e503257e0a5668dc93d27b52d1e74febef17e3898d7 \
 --joint f208ed0d474ddf306c5d0e503257e0a5668dc93d27b52d1e74febef17e3898d7 \
 --state 5de6766f75fb890942f0abd67e96422130370a3fa279e81d1e0613e04c7e2544 \
 --checkpoint c2da9a87393d8cebee9d97e6a867e2983eaf7b3de9e7acc6261dacec6f87cec2 \
 --catalog 7f10916244c35aca57b5a82e523cc818b084c3be1ce23fdce2388db289a0c73e \
 --revision 2 --queries query.json --out request.bin
catalog query ACTUAL_CANDIDATE_PREFIX ACTUAL_JOINT_PREFIX CACHE_DIR \
 LOCAL211_BIN COMPANION319_BIN request.bin --archive-metadata-cache-only
```

For `plan` or `populate` actions tape must contain just `[["status"]]`.
The former makes no writes, the latter idempotently publishes only exact
derived immutable cache objects. `stage-one` and
`stage-manifest-stop` are private supervised crash-test actions, not
authoritative joint publication.

The query tape `KBDMQR01` = magic8, candidate/active joint/requested joint/
state/checkpoint/catalog pins (six 32-byte values), active (0) or
historical (1) mode byte, revision byte, LE u16 query count. Tags1 status;
2 block ID32; 3 selected height LE8, cross-checked against actual physical
forward/reverse map; 4 global sorted metadata page (offset LE8, limit
LE2). At most 2,048 input bytes, 32 queries, 128 per page, 1,024 combined
page limit. Physical page lookups re-read immutable files and compare
exact expected byte vectors derived from sealed original history. Guard
joint and candidate active provenance before and after each query;
later invalid query emits no partial JSON.

Candidate-only query is a distinct command:
```sh
catalog candidate ACTUAL_RECORDED_PREFIX LOCAL211_BIN EXPECTED_CANDIDATE_PIN BLOCK_ID --archive-candidate-only
```

## Limitations

Private archival historical cache, no current/live consensus, public
network, signing, spendability, trusted pruning adoption or production DB
claim. The tests are real fresh native processes with supervised crash
barriers between completed stable writes. No concurrent cache/state writer
lock, power-loss or arbitrary malicious replacement guarantee after the
final guard, no write to original candidate or actual joint store. This
first implementation is bounded to the exact original scope6 321-block
archive, with independently pinned expected provenance. It is not yet an
arbitrary full live block catalog; complete row/context state availability
remains explicitly bounded. Cache corruption refuses rather than silently
overwriting an immutable object.

Reproduce using Blood0.0.22/Clang19 and the actual prior captured/stored
private archival inputs:
`BLOOD=/verified/blood ./test.sh FRESH_SCRATCH LOCAL211 COMPANION319
ACTUAL_CANDIDATE_PREFIX ACTUAL_JOINT_PREFIX ACTUAL_RESTART_PREFIX`.

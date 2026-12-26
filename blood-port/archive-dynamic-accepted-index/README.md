# Original archival selected-chain accepted transaction-ID index

Body existence, transaction occurrence in a block body, and actual accepted
transaction data are different facts. This additive storage module retains
the actual original validated **accepting-block → ordered mergeset source
groups → accepted transaction ordinal and ID** data, then indexes accepted
transaction occurrences only on the originally committed selected chain of
the requested historical scope6 generation. It does not serve RPC,
calculate a new current status, write a UTXO or selected-chain pointer, or
turn a recorded candidate into a live admission proof.

The native cold reader composes the already verified private CandidatePrefix
journal, original local211 and independent row319-only complement, exact
scope6 joint UTXO+selected-chain store, immutable metadata catalog and
body-reference index. It reuses the exact two proof-source file changes from
the sibling acceptance RPC module's verified `retain_acceptance` helper
(`integrated/replay.blood`, `bridge/bridge.blood`). That helper retains the
actual accepted source lists consumed by the native sequence/accepted-state
replay and cross-binds them to exact original canonical body IDs and
ordinals in sealed History. No RPC or transport source is copied. The getter
`kaspa.archive_history.accepted_records(h,row)` cannot be used to issue
arbitrary History, and genuine genesis itself is not an accepting block.

## Actual original data

Independent original context and exact typed acceptance receipts produce
320 accepting rows, 936 ordered mergeset-source groups, including **427
empty groups**, and 616 accepted original transaction occurrences across
all archived source branches. The selected parent contributes coinbase
ordinal0 first, while other source coinbases do not enter the group's
accepted IDs. Later accepted ordinary transaction ordinals and full hashes
are checked against the exact original validated source receipts; the
preceding prefix contains no accepted ordinary transactions. The canonical
KBACRPC1 pin exactly matches the sibling's independently verified native
acceptance table:

`4dd18e97dedf5a4d318fa6a5fadb8ba5d2b1d5af841d340ecdf96d1a53361633`

Selected generations:

| Archive row | Selected path rows | Ordered selected source groups | Accepted IDs | Coinbase / ordinary |
|---|---:|---:|---:|---:|
| 211 | 69 | 207 | 68 | 68 / 0 |
| 320 | 109 | 319 | 215 | 108 / 107 |
| 211 deliberate inverse | 69 | 207 | 68 | 68 / 0 |

Actual forward generation adds 147 accepted occurrences (40 coinbases +
107 ordinary) and exact inverse removes those same 147; prior low index
bytes are reused. A source body's existence is not acceptance of its own
transactions. Independent local nonancestor row319 and the own row320
body/transactions have body availability in the tested high archive, but
no accepted occurrence on that high selected past. A block lookup returns
groups only when its accepting block is included in the requested
historical selected chain (not a virtual/live acceptance claim).
No wallet spendability is implied.

## Physical layout

**KBDACGR1**: one shared immutable 126,110-byte group object. Header
8-byte domain, LE-u16 counts 320/936/616. For each row (1..320 chronological)
LE-u16 row, accepting ID32, original sequence32, LE-u16 group count.
For every original ordered source group: LE-u16 source row, source ID32,
canonical body SHA25632, LE-u16 accepted count; each accepted entry ordinal
LE-u16, transaction ID32 and full transaction hash32. Empty groups
retained. Trailing SHA256 over preceding bytes. No tx/body payloads copied.

**KBDACIX1**: exact immutable selected-generation tx reverse index.
Header domain8, LE-u16 selected chain/group/accepted counts; selected rows
(LE-u16 source row + ID32) in original selected-path order; accepted
occurrence references (ID32, accepting height, accepting row, source group,
source row and transaction ordinal, each LE-u16). References sorted by raw
ID then full coordinate; no assumption that a transaction ID is globally
unique across historical branches. Exact 5,248-byte low/inverse object and
12,782-byte high object, checksummed. A returned occurrence must resolve
the precise group ordinal, tx ordinal/ID/full hash and the prior physically
verified source body reference.

**KBDACMF1**: one immutable 464-byte manifest per already committed
scope6 joint generation, with revision/row, exact joint/state/checkpoint/
metadata/body-index/body-reference/proof/candidate/path/acceptance-table/
group-object/selected-object digests, exact counts and lengths, checksum.
Both immutable objects and prior physical inputs revalidated before writing
this manifest. No independent active pointer. The existing KBDJMAP1
pointer and exact committed lineage remain sole authority for selecting a
generation. Stable staged objects alone do not expose an acceptance view.
Final six new files (one shared group object, two selected objects, three
manifests). Conflicting or missing prior objects fail closed; old historical
manifest remains usable only if its original joint generation and all
associated exact physical sources remain valid. Single private lab writer,
no multiwriter lock/hostile path-race/power-loss claim.

## API and CLI

`kaspa.dynamic_store.accepted_index_prepare(BodyIndexView,expected_index_pin)`,
`accepted_index_report`, `accepted_index_stage_one`,
`accepted_index_publish`, `accepted_index_open` require opaque prior
validated view and full sealed acceptance proof/table. `AcPlan` /
`AcView` are opaque. `accepted_index_status`, `accepted_by_tx`,
`accepted_by_block`, `accepted_page` revalidate physical source refs and
joint-bound manifest; results include source body locator/digests,
accepting block ID/row/height/sequence, transaction ordinal/ID/full hash;
per-block queries preserve source order and empty groups.

Native command:

```
accepted-index plan|populate|query|stage-one-stop|stage-manifest-stop \
  CANDIDATE_PREFIX JOINT_PREFIX META_DIR BODY_INDEX_DIR ACCEPTED_INDEX_LAB_DIR \
  LOCAL211 COMPLEMENT319 TAPE --archive-accepted-index-only
```

Writes restricted to existing canonical absolute `accepted-index-lab-*`
directories only, original sources all read-only. Query tape KBDACQR1
contains eight exact pins (candidate, active joint, requested joint,
state, checkpoint, metadata, body-index, accepted-index), mode/revision and
bounded tags 1 status, 2 txID, 3 accepting-block ID, 4 offset/limit page.
Maximum32 operations, each page at most128 entries, at most512 page entries
in a batch. No partial stdout if later query invalid. `make_query.py`
prepares exact original generation tapes. Any unknown ID or source body
not accepted on the requested selected past returns empty reverse or null
block acceptance, never a fabricated consensus result.

## Exact pinned Rust responsibilities

- `consensus/core/src/acceptance_data.rs`: ordered
  `MergesetBlockAcceptanceData {block_hash, accepted_transactions}`,
  each `AcceptedTxEntry {transaction_id,index_within_block}`.
- `consensus/src/pipeline/virtual_processor/utxo_validation.rs`:
  actual ordered source handling, selected-parent coinbase prepended and
  only validated ordinary transactions inserted in mergeset acceptance.
- `consensus/src/model/stores/acceptance_data.rs`:
  `AcceptanceDataStoreReader::get`, `DbAcceptanceDataStore::insert_batch`,
  `delete_batch` block-hash keyed typed storage. This Blood historical
  auxiliary index is not Rust's bincode/RocksDB physical schema.
- `consensus/src/pipeline/virtual_processor/processor.rs`:
  `commit_utxo_state` actual acceptance-data+root write, and
  `commit_virtual_state` joint UTXO and selected-chain batch; this module
  only observes their scoped archived Blood analogues.
- `consensus/src/model/stores/{block_transactions,headers,selected_chain}.rs`:
  precise body/header source and forward/reverse selected-chain lookups.
  Sibling acceptance RPC separately projects the original selected chain
  diff and flattened IDs; no duplicate RPC server or transport is added.

## Verification procedure

`oracle.py --check` reconstructs all original ordered records from exact
public archived source context and typed receipts, compares the sibling
exact accepted source table, and independently encodes group/selected/
manifest bytes. It contains no new raw capture or compressed opaque data.
`test.sh` uses the exact actual saved previous candidate/joint/metadata/
body stores and local inputs; tests isolated native processes using private
copies, real SIGKILL at completed stable stage boundaries, exact cold
recovery, current/authority/stale/corruption refusals. Independent
`verify_physical.py` reads actual immutable index files and resolves
ordered accepted group/source IDs/ordinals against actual original
body-reference data, original local source bytes and actual recorded
candidate body objects. See VERIFICATION.md.

Scope is original Custom450 archived Devnet skip-PoW source, not current
Testnet-10 consensus, public peers, synchronized wallet, spendability,
signing, broadcast or production adoption. No current write capability.

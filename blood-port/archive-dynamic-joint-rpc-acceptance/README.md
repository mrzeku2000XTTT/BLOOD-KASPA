# Native archived accepted transaction IDs and ordered chain difference

Additive source-only to original dynamic scope6 archive joint state,
GetBlock, GetBlocks and historical chain-path query. Uses the existing
actual original native replay and public archival evidence, **not** a
list of every transaction in block bodies labeled accepted. No prior
source file edited outside deterministic staged source copy; physical
state/selected-chain codecs, scope6 marker, original proof and all
independent physical expectations unchanged.

## Actual verified acceptance records

The already existing original native replay checks exact transaction
ID/full hash/ordinal against each actual accepted/declined source spend,
native original reward/state and declared sequence commitment. Previously
only counts, roots and branches were retained. The staged-only
retain_acceptance helper in stage.py now stores each exact immutable
ordered source record that was passed through checked_branch and
require_commit; no second full replay. For the earlier prefix, the
existing native proof has already checked prior exact accepted-state
and sequence commitments with no ordinary accepted sources before row213
and actual zero declines/correct ordinary counts in rows213..221 before
constructing retained source vectors. Later records directly use the
verified checked_sources result, retaining any exact accepted entries
and empty source groups. Count of accepted entries must match the
actual native sequence receipt accepted_count (ordinary accepted + one
selected parent coinbase). Arbitrary source or byte input cannot mint
the sealed original Proof.

The existing History binder then checks every retained source ID,
ordinal, exact transaction ID, original selected parent source and
ordered source groups against its own independently decoded canonical
original block body and sealed proof chronology. A private accepted
table is part of opaque History; public read-only
kaspa.archive_history.accepted_records(History,row) yields the data only
for known accepting rows (genesis0 has no acceptance data). Public
record structs are not authority constructors. The separate index
consumer can reproduce these exact two staged source changes by calling
stage.py retain_acceptance(root) against exact pinned original
integrated/replay.blood and bridge/bridge.blood; the helper verifies the
old source hashes before transforming only those files.

Original verified full table all320 accepting rows: 936 ordered source
groups including427 empty groups, 616 acceptance-ID occurrences across
all original accepting blocks (not a count of unique chain txs).
Independent source oracle computes original tx IDs and full hashes
from pinned public archive, checks actual source spend receipts and
exact ordered merge lists, retains empty groups and selected-parent
coinbase at ordinal0. Table commitment KBACRPC1 SHA256 of tag,
LE64 row count, each accepting row LE64+block hash32+LE64 group count,
each source hash32+LE64 entry count, then each accepted ordinal LE64 and
txid32 in source order:
`4dd18e97dedf5a4d318fa6a5fadb8ba5d2b1d5af841d340ecdf96d1a53361633`.
This is a local immutable provenance pin, not a newly invented consensus
commitment. Native query process derives and reports this independently
before opening the socket. Full retained history is still archival after
inverse, while actual query added chain comes solely from current active
archival physical map and original verified selected path.

## Exact historical chain/acceptance RPC

On the explicit private generation-pinned archival
/blood.archive.v1.ChainArchive/MessageStream_<joint hash> route, original
official GetVirtualChainFromBlockRequestMessage / ResponseMessage
(1029/1030) now support includeAcceptedTransactionIds.
Original selected-chain common ancestor from actual verified physical
forward/reverse map, removed block IDs high-to-low, added low-to-high.
The accepted-ID entry for each *added accepting block* includes the
ordered flattened source transaction IDs. Selected parent's coinbase
first, only other actual accepted ordinary IDs, never nonselected
coinbase, never accepting block's own transactions just because their
body exists. Canonical source group list cross-checks exact reconstructed
original DAG mergeset. Missing/inconsistent records refuse; no empty
fabricated acceptance result. The source-group count, including empty
groups, is used for original whole-group budget. The pinned profile
merge-set limit64 yields original chain/acceptance batch budget640.
Removed path is not budget-truncated. Whole per-accepting-block source
groups only; added chain is truncated to returned accepted-ID entry
count as upstream. Actual bounded path is below640; synthetic unit test
covers whole-group boundary. With include flag false, no acceptance
entries.

Optional minimum confirmation count maps only to historical stored
archival sink blue-score distance: trim the added tail with distance
less than or equal to threshold, explicit zero unchanged, never trim
removed path. This is the original score filter scoped to verified
archival generation, NOT a current transaction-confirmation or
spendability statement. Current normal RPC endpoint and actual current
virtual-chain notifications remain unavailable. Original upstream
GetHeaders is explicitly NotImplemented; no fake header RPC.
See RUST-MAPPING.md for exact source paths and semantic boundaries.

Expected notable original archival cases:
- Genesis→high320: 108 accepting selected-chain entries, 319 ordered
  source groups, 215 accepted IDs (108 selected coinbase +107 ordinary).
- Low211→high320: 40 additions,147 accepted IDs.
- Old fork256→high320: five removed,30 additions,108 accepted IDs.
- Historical sibling319→high320: remove319/add320, four accepted IDs;
  its own local-only body not falsely selected/accepted by high.
- Inverse high320→low211: 40 removed, zero added, no accepted entries.
- Genesis→inverse211: 68 additions and68 selected-parent coinbase IDs.
  Historical own high320 remains known but outside active archival
  selected path.
- Minimum historical distance5 from211→high320 trims40→37 added
  entries,147→138 IDs; explicit zero is unchanged; large threshold320
  removes all additions. With include flag false, no accepted payload.

## Reproduce and source-only publication

Pinned Blood0.0.22 LLVM/Clang19, pinned original public archive/schema,
Python, official protoc or vtkprotoc-pv5.13, curl h2c, private
user/network/PID namespace. The exact source stage is assembled from
prior frozen original historical range stage or supplied via --base.
Optional same exact prior native upstream reader and original reference
producer/input roles may be reused as peer; all actual native peer
messages still independently received. The actual verified receiver
constructs all responses from its own exact native acquired and local
verified history. No response payload or expected acceptance table
passed to its executable. Each original root and receipt is retained
from actual native computation, independent source oracle checked
separately, and all query connections recheck physical scope6 joint
and prior upstream files.

```sh
python verify.py --blood /verified/blood --scratch /private/new \
 --receipt /private/verification.json --capture /private/actual.json
```

Inspect independent source-derived ACCEPTANCE-ORACLE.json and the
sanitized native verification receipt. Actual capture is a private
native verification output; raw or opaque encoded capture is not
distributed in this source-only package. The source oracle, complete
inspectable production code, native test and pinned public original
fixtures suffice to rerun in a fresh isolated lab. No current
network/status/PoW/transaction-confirmation authority or public peer.

## Measured native isolated verification

Actual upstream native original proof/retained depth/virtual/state
reader consumed the exact459 observed protocol messages (native PID40;
producer PID39). Both independent actual dynamic receivers then
negotiated and received exact original146-application-message
acquisition (26 outgoing,120 replies), full original verified native
archive with original independent local319 complement only after actual
transport closure. Actual accepted-RPC server was the same process
as each corresponding validated scope6 state receiver: high PID960,
inverse PID1280. All actual source bodies/IDs, original P2P raw request
and response equality and pinned official schema roundtrip checked.
119 original remote response raw/hex/payload absence checks in native
requester executable and local input files passed.

Each process computed all320 original acceptance records from the
retained actual native proof, yielding936 ordered source groups,
616 accepted ID occurrences and427 empty source groups, exact canonical
pin4dd18e97dedf5a4d318fa6a5fadb8ba5d2b1d5af841d340ecdf96d1a53361633
matching the independent source oracle. No newly reconstructed
acceptance IDs from body-only presence. Actual high and inverse tables
are proof-identical retained historical data; only added selected
block IDs in active archival generation are returned.

All12 independent actual curl h2c gRPC connections passed with17 exact
official protobuf responses (16 positive historical chain paths, one
typed unknown archive error). Actual ordered path lists and flattened
accepted IDs independently verified from every returned official
decode; across repeated high/inverse queries896 accepted-ID occurrences
and393 accepting-block records (not unique transaction count).
High759 occurrences/256 accepting-block records; inverse137/137.
All six refused gRPC query streams returned zero application bytes,
including malformed after a buffered valid request, wrong/current/old
generation and actual current notification subscription/official route
refusals. Previous selected path branches, inverse removals without
added acceptance, and archive-only score threshold preserve exact
original semantics. Every query verified all108 active high state/map
files or156 inverse files byte-identical to independent original
physical oracle, plus prior upstream43 files untouched.

Final exact400 staged source files, fresh reproducible stage equals
compiled stage. Two package checks and lints pass (three inherited
unrelated graph search advisories, zero new). Two VM/two native unit
tests including accepted merged-group boundary and optional historical
score parser, four external compiler privacy refusals, including forged
opaque Proof, forged History and private issuer denial. Exact staged
replay retention source SHA
`ac8a5ac04dd9559c0c04f0a31e8a89e171b528536f55146f0274e9465882745f`,
History retention source
`055feb90d0595beb77b2460c473fe9c1c4fcf4736f4074cab70f4a15a20db9cb`.
Native requester
`d8be0d45b87ce395eaf8c4e2ca73f65747694f816a19ed91858068400410d285`,
previous exact original upstream reference reader release
`306e35b78e8933efa2f9fdc39e358ab9ea522572fb8e51c3ee3ca3a8542efc6c`.

The actual raw observed capture (1,113,157 bytes, SHA256
`959de90abe6f0fdfdcc39ea2a899ea5ed5bc87d234a92ac10294e7801b87a383`)
is withheld from this source-only package. No raw or opaque compressed
capture, encoding manifest or capture decoder is distributed. The
sanitized VERIFICATION.json preserves the actual independent counts,
proof/source/state/response hashes and reproducible rerun command.
The public original source-derived ACCEPTANCE-ORACLE.json remains
inspectable plain JSON. No current node, acceptance notification,
pruning adoption or transaction confirmation/spendability claims.

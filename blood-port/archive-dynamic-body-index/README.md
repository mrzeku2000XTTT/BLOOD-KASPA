# Original archival body availability, without copying the bodies

The preceding dynamic receiver and candidate journal proved exact body
observations; the scope6 joint state and immutable block catalog proved a
bounded original archival context with a selected chain and UTXO checkpoint.
This package closes a distinct storage gap: a persistent **body reference
index** that can answer whether an independently verified historical block's
canonical body is physically resolvable from its exact original source, rather
than trusting a metadata "has body" flag or writing a second block store.

It is a Blood-native cold-only additive package over the exact previously
verified stages. No network, live receiver, current state writer, candidate
writer, RPC server or new consensus authority exists in this entry.

## Exact original inputs and lineage

- Scope6 joint original archive (211 → 320 → deliberate archival inverse 211),
  156 files, active pointer KBDJMAP1. A historical manifest must already be
  committed on this lineage, even if later no longer active.
- Prior immutable metadata cache, 35 files, with the respective all-321-record
  KBDMCAT1 catalogs. Every metadata page must remain valid. The body index does
  not infer selected membership from acquisition order; it uses this exact
  jointly verified generation and its metadata.
- Actual recorded 146-event native dynamic acquisition, 108 originally
  received block bodies, 216 original transactions, committed candidate
  generation 5b93c11b…0accce, physical 157-file journal. All events are
  replayed and validated as recorded-only evidence by ColdEvidence; the 108
  body objects are explicitly matched to associated actual field10 request
  ordinals, fresh response routes, and raw received field2 envelopes.
- Separate original local KBDLOC01 prefix body file, rows 1…211, exact pinned
  bytes; independent row319-only KBDARC01 complement/ID roster, exact pinned
  bytes. Row319 is never called a received body. Configured Devnet genesis
  row0 comes from the already verified canonical genesis source.

The 37-observation actual previous separate-process-restart journal (11
recorded checked bodies, 38 files with route anchor) cannot substitute for
the complete original archive. Corrupt or missing candidate-object bytes
cannot be repaired or masked by a cached body reference.

## Format and visibility

`KBDREF01` is one canonical 58,785-byte immutable content-addressed reference
object: 8-byte domain, LE-u16 count321, 321 records of 183 bytes sorted by
raw ID, then SHA256 of the preceding bytes. Each row:

| field | width |
|---|---:|
| block ID, original source row | 32, LE2 |
| source origin: configured genesis/local/recorded/complement | 1 |
| exact source content pin (local/comp file SHA, candidate KBDOB001 object SHA, or domain-scoped genesis identity) | 32 |
| byte offset or actual event ordinal | LE4 |
| raw length, canonical body length | LE4 each |
| raw/header/body SHA256 digests | 32 each |
| actual request ordinal (65535 if not applicable), route, transaction count | LE2, LE4, LE2 |

The references include no canonical body payloads. Canonical bodies are
resolved from the original local binary slices or actual immutable candidate
envelope object (strict parse, exact canonical header hash, original
BlockBodyMessage nested bytes, exact hash Merkle root). All source digests,
body lengths, transaction counts and header/body metadata match the sealed
original archive. The origin0 genesis domain is
SHA256(KBBDGEN1 || canonicalHeader || canonicalBody); it is not a file claim.

`KBDAVAL1` is a 422-byte immutable manifest per already committed joint
generation: original revision/row, joint/state/checkpoint/catalog/proof,
candidate/local/complement/graph/recorded-body/index object pins, count
breakdown (1/211/108/1), exact reference object length, trailing checksum.
All three historical generations refer to precisely the same content
object; association with selected/nonselected/outside-anchor status varies
with the original verified metadata and joint pointer, including inverse.
The index is published only after the reference object, complete prior
metadata/source proof, and exact joint generation are revalidated. No
second active pointer or active-state marker. Unpublished object alone is
never visible. Reopen requires every relevant file and independently
expected generation pin. Idempotent publish verifies exact bytes; existing
conflicting or corrupt objects refuse, rather than replacing evidence.
No body raw payload storage duplication; the reference object is overhead,
not a compressed body store. The count/size bound is the original 321-row
archive scope only; no production-scale throughput or pruning claims.

## API

- `kaspa.archive_dynamic.body_source_open(ColdEvidence,local_path,comp_path)`
  and `body_source_refs`, `body_source_guard`, `body_source_read`: typed
  original-source resolution. The source is opaque and only created using
  sealed ColdEvidence. Public BodyRef is descriptive data, not authority;
  a requested reference must byte-exactly match the actual validated source.
- `kaspa.dynamic_store.body_index_prepare(MetaView, local_path, comp_path,
  expected_index_pin)`, `body_index_report`, `body_index_stage`,
  `body_index_publish`, `body_index_open`: opaque plan/view. No arbitrary
  historical status or body availability flag can authorize this index.
- `body_index_status`, `body_index_lookup(...,include_body)`,
  `body_index_page`: recheck prior joint/metadata/source and physical
  index/manifests; canonical wire bytes optional; bounded pagination.
  Missing unknown ID is null, not block rejection or current status.
- Native CLI `plan|populate|query|stage-object-stop|stage-manifest-stop
  CANDIDATE_PREFIX JOINT_PREFIX META_DIR BODY_INDEX_LAB_DIR LOCAL COMP TAPE
  --archive-body-index-only`. The query tape KBDAVQR1 has seven pinned values
  (candidate, active joint, requested joint, state, checkpoint, metadata,
  availability index), mode, revision, count and bounded query records.
  Tags 1 status, 2 ID reference, 3 ID plus source body wire, 4 offset/limit
  page. `make_query.py` constructs a tape for the exact original archival
  generation. At most32 operations, 4 raw-body requests and 1,024 paginated rows
  (each page ≤128); no partial JSON upon an invalid later query.
- Writes only under existing canonical absolute private directory
  `body-index-lab-*`; all originals read-only. Stable filesystem object and
  manifest write primitives from the prior native cache. Single lab writer,
  no multiwriter lock, arbitrary hostile path-race or real power loss claim.

## Pinned Rust reference responsibilities

The Rusty Kaspa v2.3.0 body store is
`consensus/src/model/stores/block_transactions.rs` (block hash→tx body);
`headers.rs`, `statuses.rs` and `selected_chain.rs` in the same directory
supply separately typed header/status/chain membership. Here proof provenance
and relative historical status are explicit and fail closed; the Blood
reference index is **not** Rust's RocksDB physical encoding nor a full
status transition service. Wire/body provenance corresponds to
`protocol/flows/src/ibd/` and original block/transaction protobuf schema.
Underlying scope6 chain+UTXO atomic generation corresponds to
`consensus/src/pipeline/virtual_processor/processor.rs`,
`stores/{selected_chain,utxo_diffs,utxo_set,virtual_state}.rs`,
`database/src/{writer,access}.rs`. This additive reference cache cannot
perform any of those current virtual-state updates.

## Reproduction

`oracle.py --check` derives exact references and all three expected
manifests from the original pinned public archive source plus actual prior
native acquisition receipt (independent protobuf nested message parsing).
`test.sh` requires the original *actual* saved local files, candidate,
joint, restart and metadata store paths from verified previous package
runs; it uses only private copies for crash/error controls. Use Blood
0.0.22 with verified native toolchain. All tests run isolated loopback-only
namespace, but this CLI has no socket effects. See VERIFICATION.md.

This is historical skip-PoW archive-only evidence. No public peers, current
predecessor authority, consensus status issuance, synchronized wallet,
spendability, signing, broadcast, active current state, or production node
database are claimed.

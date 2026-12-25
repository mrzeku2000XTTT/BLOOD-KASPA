# Pruning-point UTXO import (bounded Blood offline prototype)

Actual pinned Kaspa pruning-point UTXO chunk syntax, incremental MuHash
verification against an independently supplied header claim, and a fail-closed
new-file snapshot artifact. No live peer, pruning proof authentication,
real node DB, consensus state activation, signing, or funds.

## Exact pinned upstream sources

Paths relative to Rusty Kaspa v2.3.0 checkout:

- `protocol/p2p/proto/p2p.proto`: PruningPointUtxoSetChunkMessage,
  OutpointAndUtxoEntryPair, Outpoint, UtxoEntry, ScriptPublicKey, Hash,
  TransactionId, RequestPruningPointUTXOSetMessage, and
  DonePruningPointUtxoSetChunksMessage. The outer KaspadMessage envelope
  payload field for chunks is 25, Done is 34, as defined in
  `protocol/p2p/proto/messages.proto`. This package receives the
  **nested chunk and Done bodies**, not wrapping KaspadMessage or gRPC.
- `protocol/p2p/src/convert/messages.rs`, `convert/tx.rs`,
  `convert/utxo.rs`: exact protocol-to-consensus row conversions;
  required outpoint/entry/hash/script nesting, u32 index, u16 script
  version, optional covenant Hash and all other field widths.
- `protocol/flows/src/v10/request_pruning_point_utxo_set.rs`:
  sender queries chunks of up to 1000 outpoints, verifies session
  pruning point and emits explicit Done.
- `protocol/flows/src/ibd/streams.rs`, `ibd/flow.rs`:
  stream detects explicit Done or UnexpectedPruningPoint and combines
  downloaded UTXO chunk commitments.
- `consensus/src/consensus/mod.rs`,
  `append_imported_pruning_point_utxos`: writes pruning UTXO rows and
  combines per-entry MuHash.
- `consensus/src/pipeline/virtual_processor/processor.rs`,
  `import_pruning_point_utxo_set`: checks current expected pruning
  point and finalized MuHash against that header's UTXO commitment
  before setting position and proceeding to virtual copy. The real
  upstream procedure also validates pruning point transactions,
  updates actual status/multiset stores and calculates virtual state;
  those later steps are not implemented here.

Uses previous actual Blood `storage-codec`, `storage-value`,
`utxo-state`, `utxo-commitment`, `utxo-persistence` and
`peer-header-transport` sources without prior edits.

## Codec and staging

`decode_chunk` / `encode_chunk` implement the actual nested protobuf
fields, including empty ScriptPublicKey (still required as a nested
message), zero/default scalars, wide output index, u64 amount and
DAA, u16 script version, canonical Boolean and optional 32-byte
covenant ID. Encoder emits canonical proto3 order/default omission,
checked byte-for-byte against actual libprotoc 3.13.0. Decoder is a
strict bounded subset: refuses duplicate singulars, unknown fields,
nonminimal/truncated/overflowing varints, wrong wire types, nonboolean
values, absent required messages and bad widths. Prost may accept more
wire representations; this stricter behavior is intentional, not a
claim of complete arbitrary protobuf acceptance. The codec does not
check monetary policy or transaction/script validity.

`Pin` includes exact header wire bytes, **independently supplied
expected pruning-point hash and commitment**, and a caller's explicit
`externally_authenticated` declaration. Actual prior peer-header parser
reconstructs canonical hash and header UTXO commitment and compares
both to the pin. The declaration is **not cryptographic proof**. No
proof chain/selection/finality/authentication is derived by this package.
If proof is absent/untrusted, mark false: inspection is allowed, durable
publication is refused. Reopening requires the independently supplied
pin again; a stored artifact cannot assert its own trust.

`begin` creates immutable empty state and MuHash. `append` requires the
same locally requested pruning hash and next local chunk ordinal, stage
bounds, valid chunk bytes and actual logical duplicate-free UTXO diff.
Incremental MuHash is produced by the existing actual UTXO state/commitment
module. Duplicates in a chunk or across chunks refuse, instead of silently
overwriting. Chunk ordinal and pruning hash are *local session bookkeeping*:
upstream nested chunk does not encode them. No network transport is claimed.

`finish` requires at least one observed chunk, exact observed count, same
pin and explicit empty nested Done payload. The actual staged root must
match the independently pinned header commitment. Independently rebuilds
the entire state and root as a second check. Sorts outpoint rows by actual
canonical compressed storage keys, builds the previous actual revision-zero
snapshot with current storage-value codec, encodes canonical whole chunk.
Repartitioning or reordering input gives an identical canonical artifact.
This lab accepts smaller artificial partitions; it does not model real
1000-entry flow-control or prove a peer sent a complete stream independently
of matching the authenticated commitment.

## Atomic local artifact (not Kaspa's DB format)

Private `Verified` can only be created after those checks. It carries
canonical row witness, snapshot image and header matching commitment.
`artifact` encodes:

- magic KBPPRN01, version 1, three LE u32 byte counts (header, canonical
  chunk, embedded snapshot),
- original exact pinned header wire,
- sorted canonical full UTXO chunk witness,
- actual previous KBP10DB! canonical snapshot (prefix-27 logical UTXO
  rows only; no invented real pruning-store prefix or virtual-state marker),
- LE CRC32 footer.

`inspect_artifact` / `reopen` check outer CRC, bounds, exact pinned
header wire, actual prior nested snapshot decoder, parse all UTXOs and
recalculate their complete MuHash. Rebuild exact snapshot and whole
artifact bytes; refuse changes even if outer checksum was recomputed.
Both CRCs are for accidental corruption, not proof authentication.

`publish` requires a caller-authenticated private Verified and creates
only a **new** artifact path in a private, serialized single-writer
directory. Uses actual Blood `Fs.write_durable(..., Stable)` and
no-follow bounded reads, verifies entire artifact after reopening.
Exact identical existing file is idempotent; any other existing,
corrupt or unreadable path refuses, no overwrite. Uncertain write or
failed readback returns CommitUnknown. This is a one-file atomic import
artifact with stable rename/sync, not a real RocksDB or virtual-state
transaction, no multi-process lock/race or ancestor-path alias protection.

## Reproducible evidence

```sh
mkdir -p /path/to/workspace-scratch/pruning-import-tests
export TMPDIR=/path/to/workspace-scratch/pruning-import-tests
python generate_fixtures.py   # libprotoc 3.13.0 or installed proto3 protoc
python run_tests.py /path/to/blood vm
# Configure verified LLVM 19 native toolchain / BLOOD_CC if required.
python run_tests.py /path/to/blood native
```

The generator uses libprotoc against the original pinned p2p.proto,
previous independent public-parameter Python MuHash oracle's synthetic
row preimages/root, independent Python canonical header hashing and
snapshot/artifact serialization (byte-for-byte), and one pinned static
public TN10 genesis specimen (empty UTXO set, deliberately unauthenticated
review-only). 25 exact fixture byte vectors include zero/default, max
structural widths, long script + covenant, missing nested required
fields, malformed widths, exact artifact, and self-consistent
CRC-correct missing-row artifact whose pinned root does not match.
Fixtures are deterministic; no live source or keys.

Final **11/11 pure VM, 14/14 native tests passed, check and lint clean**.
Tests cover codec parity and malformed cases, multiple chunks, reordered
or repartitioned input, duplicate/nonsequential chunks, wrong point,
mismatched header/commitment, incomplete Done, explicit final empty
chunk, stage cap, independent exact snapshot+artifact bytes, corrupted
artifact and checksum-valid forged omission, unauthenticated refusal.
Native TempDir actual stable publish/readback/idempotent retry and foreign
file refusal, actual simulated storage exhaustion, and **176 integrated
crash state checks across 5 cut edges**: target artifact absent or exact
full committed rows and pinned root, never a partially valid image.
Simulator evidence is model-specific, not hardware assurance.

## Limits

- Parser <=1000 entries / 2 MiB chunk; aggregate state <=256 rows,
  <=64 chunks, <=1 MiB actual embedded snapshot, <=4 MiB artifact,
  <=256 KiB header. Intentional laboratory limits, not real network
  pruning-set scale. No partial on-disk chunk staging/restart; accumulation
  is in memory, publication only after complete verified root.
- Caller must independently prove actual pruning-point selection,
  authenticity of candidate header and chain/finality, actual stream
  context and authorization; no independent proof authentication occurs
  even when external attestation true. No pruning-point body transaction
  validation, KIP-21 SMT synchronization, real consensus status/virtual
  state updates, database migration or live sync. A validated artifact
  is not proof of mainnet safety or permission to import into a real node.

# Pruning trusted data transport (bounded Blood offline replay)

V0.10. Bridges the missing actual protobuf representations for the existing
pruning-point IBD coordinator's typed metadata stage. This new package
produces conditional evidence; it **does not modify previous coordinator
code, perform consensus import, contact any peer or open any real DB**.

## Pinned source contract

Rusty Kaspa 2.3.0 bundled source:
- `protocol/p2p/proto/p2p.proto` (231–300): DaaBlockV4 (header/ghostdag),
  BlockGhostdagDataHashPair (hash/ghostdag), GhostdagData (score, variable BE
  Uint192 work, selected parent, merge-set blues/reds and anticone sizes),
  PruningPointsMessage, BlockWithTrustedDataV4Message (block, repeated u64
  deprecated indices), TrustedDataMessage and TrustedDataChunkMessage.
- `protocol/p2p/proto/messages.proto`, message oneof 37, 40, 47, 51, 52, 56,
  66, 67 and request/response IDs 102/101.
- `protocol/p2p/src/convert/{messages,ghostdag,trusted,block}.rs`: required
  nested values, variable-width big-endian Uint192 (max 24 bytes including
  allowed zero padding), KType u16 conversion, required BlockMessage header;
  an empty transaction list is header-only. See also
  `math/src/uint.rs::{to_be_bytes_var,from_be_bytes_var}`.
- `protocol/flows/src/ibd/trusted_data.rs`: legacy unchunked 52 or V11
  metadata chunks 66 until 67, empty chunk forbidden, default 120-second per
  read timeout; 240-second accumulated metadata receive time and <1 GiB
  in Rust. This lab uses much narrower byte/item caps.
- `protocol/flows/src/ibd/streams.rs::TrustedEntryStream`: received entry 51,
  done 37, blank RequestNextPruningPointAndItsAnticoneBlocks 56 every 99
  accepted entries. `protocol/flows/src/ibd/flow.rs::
  sync_and_validate_pruning_proof`: history genesis first and proof pruning
  point last, consistency with proof-root pruning references, independent
  finality, first trusted entry full pruning block, full bodies before
  header-only chain segment. Header-proof path requires V11; V10 support
  here is only the legacy trusted-data transport representation.
- `protocol/p2p/src/convert/model/trusted.rs::build_trusted_subdag`: map
  ghostdag metadata (DAA entries override standalone); link full entries,
  include additional DAA header-only blocks; prune missing references;
  unknown selected parent → ORIGIN, known parent must have strictly less
  blue work; stable topological ordering by header blue work.
  Header-only chain segment remains separate. ORIGIN is 32 bytes 0xfe from
  `consensus/core/src/blockhash.rs`.

## Implementation

- `wire.blood`: exact field numbers, strict bounded protobuf decoder.
  `decode_points`, `decode_ghostdag`, `decode_daa`, `decode_pair`,
  `decode_metadata`, `decode_entry`. Actual prior Blood
  `kaspa.peerheader.decode_header` computes exact canonical BlockHash;
  for full blocks actual prior `kaspa.peerblockbody.decode_block` validates
  the canonical full-transaction-hash Merkle root. Header-only entries
  explicitly have no body check. Supports packed and unpacked repeated
  uint64 indices, preserves but deliberately does not interpret them: Rust
  states these indices are no longer used in its trusted sub-DAG rewrite.
- `session.blood`: V10/V11 typed actual prior peerstream Envelope. Requires
  caller-supplied independently authenticated proof pin (genesis, exact
  pruning hash, exact claimed UTXO commitment, referenced pruning roots);
  validates canonical history identities against that pin. Enforces
  field order, blank routing, both time bounds and strict cumulative bytes.
  First entry must contain the exact pruning point with a valid body
  commitment; later full bodies cannot follow header-only entries.
  Requires next-batch request after the 99th entry before any subsequent
  response, including Done. Duplicate entries, duplicate per-tier metadata,
  incompatible canonical metadata, wrong pin and interrupted streams fail
  closed and erase internal review/evidence.
- Done links actual canonical header/body identities to metadata. Legacy
  standalone ghostdag can be linked to a full entry lacking a DAA row;
  DAA-only headers retained separately from full bodies. Header blue score/
  work must equal matching metadata. Missing metadata for any full body is
  a terminal error. Pruning of absent merge-set/anticone references and
  ORIGIN fallback are explicit/countable, matching upstream behavior; known
  selected parent must strictly decrease in blue work, then stable work
  sort. Header-only chain segment retained independently in arrival order.
- Review is not permission to import. `authorize` additionally requires
  exact pin and independently supplied finality, metadata context validation
  and consensus application readiness. False/missing assertion refuses and
  erases internal review; evidence is inaccessible before authorization.
  The success type remains an offline evidence value, **not a validated
  consensus snapshot, authenticated proof or DB commit**. True assertions
  are only caller attestations; a dishonest caller can lie.

Bounds: whole session payload strictly below 2 MiB, header wire and retained
canonical preimage at most 256 KiB each (prior decoder has its own expanded
parent limits), ≤128 metadata/history/entry items and linked blocks,
≤128 merge-set/anticone refs, ≤256 combined indices; prior body/transaction
decoder limits retained. Strict supported subset: rejects unknown fields,
non-minimal varints, duplicate singular fields, duplicate entries,
duplicate or cross-colored references and ambiguous conflicting legacy/DAA
same-hash metadata instead of relying on prost's permissive merge semantics.
Bounds are materially smaller than full Kaspa and reject legitimate large
inputs. Metadata total timeout in this lab also applies when receiving End.
No trusted metadata consensus calculation, DAA window proof validation,
full PoW, finality, selected-chain validation of header-only tail, network
authentication, live transport, staging consensus apply/persistence or
coordinator replacement is asserted.

## Independent fixtures and checks

`python generate_fixtures.py` constructs 47 actual pinned-protobuf/public-
synthetic and malformed vectors: system protoc for inner and outer messages;
existing verified historical public genesis and artificial pp/sink headers,
body roots and UTXO fixture from prior independent coordinator oracle;
independent Python BLAKE2b canonical hash for 3 selected nonce-distinct
synthetic header-only entries, no nonce search or network. Metadata and
trusted blocks are artificial, not real chain proofs. Includes padded work,
max u64 packed/unpacked deprecated indices, malformed lengths/missing fields,
body root mismatch, wrong route, missing metadata, inconsistent work,
duplicate refs, first/last point and actual blank request bytes.

Fixture regeneration byte-identical SHA-256:
- fixtures.blood: `c5c0a1fb7b72c6ba7fe5e18ad4cf4eab169893e7f7ab17e9cdbac73aaf7ebf00`
- fixtures.json: `d5bd15f12d1e976829128a971adf5e294afdaab14067ac137750e9ae6baed19e`

Blood 0.0.22: **17/17 selected VM, 19/19 native tests pass, check passed,
lint zero**. Pure VM/native cover complete synthetic V11 and V10 streams,
linking, sorting, prune/fallback, standalone legacy metadata, header-only
tail, exact outer protobuf, route/time/pin/authority negatives, missing
metadata refusal and actual full bodies. Two extra native tests exercise
the full 99-entry continuation boundary and 100-entry Done, and rejection
of premature Done before requested continuation. Three selected boundary
identities also pass VM.

`python run_tests.py /path/to/blood vm`, `python run_tests.py /path/to/blood native`
with dedicated workspace TMPDIR, native staged clang/LLVM 19. Harness assembles
shared declared workspace from actual prior decoder copies and verifies
byte equality of overlapping snapshots. No previous module was modified,
no new dependency downloaded, and no real state read or written.

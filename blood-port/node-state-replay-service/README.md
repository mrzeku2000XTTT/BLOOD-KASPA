# Offline node state replay service

A native-callable Blood package, **not** a listening server, full node,
public RPC API, wallet, signing interface or consensus admission service.
It exposes actual `consensus-replay-persistence` through a bounded
portable replay-intent format, exact canonical state status, trusted
offline initialization, clean reopen, idempotent replay and explicitly
authorized inverse. No external network, funds or private keys.

The reference remains the pinned Rusty Kaspa 2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`: its
`consensus/src/pipeline/virtual_processor/processor.rs::commit_virtual_state`
atomically commits UTXO diff, virtual state and selected-chain changes in a
RocksDB WriteBatch; `utxo_validation.rs::verify_expected_utxo_state`
also compares authenticated header root, KIP-21 SMT sequence commitment,
coinbase and pruning/selected-parent criteria. This callable service is
a local bounded laboratory composition of previous verified Blood modules,
not the Rust runtime/storage format and not an equivalent validator.

## Callable interface

- `initialize(cp_path, wal_path, records, claim, offline_authority)`:
  demand explicit offline mode and caller's independently authenticated
  expected initial checkpoint, MuHash root, revision 0, and empty latest
  replay receipt. The prior persistence module checks complete actual
  root before creating local state, then revalidates after creation.
- `snapshot_witness(snapshot)`: reconstruct the **complete** logical
  witness directly from actual canonical snapshot data, via existing
  current standalone UTXO value and compressed outpoint key codecs.
  Re-encode each entry to verify exact canonical bytes, reject legacy/
  noncanonical records, and check full logical-to-physical witness
  equality via prior adapter. No previous in-memory witness required.
- `inspect_snapshot(snapshot, claim, authority)` / `reopen(cp_path,
  wal_path, claim, authority)`: independently rebuild full logical
  state and MuHash, check caller's independent expected revision,
  checkpoint ID, root and latest receipt digest, validate marker/index
  structure and require clean actual journal recovery. Reject incomplete
  tails. Does not require serialized former witness; callers still need
  an expected commitment independently authenticated externally.
- `encode_intent` / `decode_intent`: pure bounded canonical binary
  format containing exact original canonical preimage, original claim,
  all ordered checkpoint steps, source header context claims, accepted
  transaction reference IDs and full hashes, exact protobuf transaction
  wire bytes, and global source ordering. Includes no filenames, I/O,
  authentication bits, credentials or acceptance status. Canonical
  decoder rejects trailing/truncated/oversized input, malformed snapshot
  and inconsistent widths/counts. The caller can retain these portable
  bytes in its own durable store before requesting mutation.
- `prepare_intent(raw, authorization)`: requires external authorization,
  including independently expected digest of entire retained original
  intent and per-step source/transaction/coinbase/UTXO authority.
  Reconstructs old witness, validates original state claim, then uses the
  previous persistence `restore` to regenerate actual chain replay and
  exact private journal Plan (including actual contextual validation and
  signature verification for the supported transaction subset).
- `execute(cp_path, wal_path, raw, authorization)`: validate exact
  retained intent anew on **each** call, then use actual prior exact-image
  journal commit. Exact retries and clean reopen yield the same canonical
  observed state status; divergent later generations are refused. The
  validated complete net diff is written as one journal generation.
- `inverse(..., raw, authorization, inverse_authorized)`: separately
  explicit caller approval required. Re-validate the same original
  retained intent and actual chain, derive inverse from its exact private
  forward after-image, and commit with exact-image semantics. Restores
  previous root, local checkpoint/receipt and logical state with fresh
  increasing revision. An exact inverse retry is idempotent; later or
  differing generations refuse. No auto recovery or tail discard.
- `claim`, `state_count`, `snapshot_digest`, `persisted_receipt`,
  `evidence_scope`, `status_bytes` expose actual observed persisted
  state, always **OfflineClaimOnly**, never "fully accepted"/"valid chain".
  Canonical status is not a transaction admission receipt nor independent
  evidence that an external request previously succeeded.

The service writes only the explicit caller-specified private checkpoint /
WAL pair using existing storage durability contracts. Portable intent
retention is the caller's responsibility (tested with actual durable
write before replay). No automatic deletion, arbitrary recovery or
external authorization provider. Retaining the exact original intent and
independent authority is mandatory to retry or invert after restart.
While clean reopen reconstructs the witness from disk, disk alone cannot
create an authenticated expected claim.

## Portable formats

All integers unsigned LE64 unless identified otherwise.

- `BRSREQ001` (9 bytes): length and exact canonical `KBP10DB!`
  predecessor image, claim revision + 32-byte checkpoint + 32-byte
  root + 32-byte latest receipt digest, step count; for every step:
  predecessor/checkpoint/before-root/after-root (each 32), POV DAA,
  source count (source hash32/header DAA/median time per source), ref count
  (source index/ordinal/id32/full hash32 per ref), item count (source
  index/ordinal/wire length/wire per item); global source roster count,
  each checkpoint32/source32. Entire raw canonical intent bound by public
  domain keyed BLAKE2b-256 `BloodReplayIntentV1`, which the caller must
  authenticate and supply independently as the expected digest. Not a
  signature or an authorization token.
- `BRSERVICE01` (11 bytes), scope byte 1 (`OfflineClaimOnly`),
  revision, checkpoint32, root32, latest chain receipt digest32, exact
  physical snapshot digest32 (BLAKE2b keyed by public domain
  `BloodReplaySnapshotV1`), logical UTXO record count, marker length and
  full verified latest `BRCPERSIST01` marker bytes. For the same state
  revision and image, status bytes are identical after first write /
  retry / independent clean reopen. Receipt bytes and physical image
  digests are local integrity/reporting fingerprints, not state origin
  authentication.

## Authority and bounds

The explicit offline-only claim flags and independent expected digest
must be established out of band. A caller making an arbitrary coherent
root claim is **never granted full consensus status**, and persisted
metadata/readable receipt hashes are not adversarial disk-authentication
proofs. Initial root must match all actual supplied UTXO records, but
their provenance and authoritative checkpoint/source acceptance/ordering
remain the caller's responsibility. Current expected state claim includes
latest receipt digest, not a complete trusted historical metadata archive;
external consumers needing exact full image identity can also independently
retain/compare the physical image digest. Private single-writer path/WAL
constraints of prior packages apply.

Intent <=4 MiB including <=1 MiB canonical previous snapshot, <=8 bounded
steps, <=32 tx/source groups, <=2 MiB aggregate transaction wires. Actual
prior journal/physical snapshot limits (256 rows/1 MiB, 128 row diff sides,
8 MiB WAL/64 frames, <=126 local checkpoint index, <=8 KiB marker receipt)
continue to apply. Dynamic physical capacity may be smaller. This service
does not reconstruct, prove or independently authenticate the true
selected DAG, complete header/coinbase/pruning/SMT rules, accepted-past
source order, real UTXO provenance or consensus state. Existing source
transaction validator scope is standard single-input v0; no general
transaction validation, networking, keys, signing or mainnet. Explicit
external scope limits must remain in every user-facing output.

## Reproduce

```sh
export TMPDIR=/path/to/disk-backed/workspace-scratch
mkdir -p "$TMPDIR"
python generate.py --check
# Verified official Blood 0.0.22 and locally staged Clang 19 toolchain.
./test.sh
```

Independent Python fixture generation reuses the prior pinned historical
Go corpus witnesses and exact independently derived MuHash roots, then
constructs exact canonical physical snapshot bytes/CRC, portable intent,
receipt and status bytes using Python struct, BLAKE2b and zlib. Two
unchanged public signatures of linked historical v0 spends are verified in
the synthetic later source contexts; no current network acceptance or
genuine historical block admission is claimed. This is a real callable
native service end-to-end test, not a mock implementation nor a
standalone network daemon. See VERIFICATION.md.

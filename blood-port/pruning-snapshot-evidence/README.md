# Verified pruning snapshot + subsequent evidence bundle (offline)

V0.10. Composes actual previous `pruning-trusted-staging`, canonical
trusted-data transport, ordinary IBD coordinator, pruning UTXO streaming,
MuHash and immutable UTXO artifact. New source only; no earlier files
changed. **No live peer, public release, RocksDB/consensus database import,
active chain pointer or payment operations.**

## Pinned source and scope

Rusty Kaspa 2.3.0:
- `protocol/flows/src/ibd/flow.rs`, `IbdType::DownloadHeadersProof`,
  `ibd_with_headers_proof`, `sync_and_validate_pruning_proof`, subsequent
  header synchronization, staging timestamp/pruning-point checks, SMT/UTXO
  and missing-body fetch. `protocol/flows/src/ibd/{trusted_data,streams}.rs`
  and `protocol/p2p/proto/{p2p,messages}.proto` determine pinned wire
  sequence, continuation and canonical identities.
- Prior `pruning-trusted-staging` binds trusted history, GHOSTDAG metadata,
  body and header-only segment to actual accepted proof identity and
  independent external staging authority. Prior `pruning-utxo-stream-state`
  and `pruning-utxo-import` recompute actual UTXO MuHash and immutable
  evidence against header commitment; prior coordinator gates subsequent
  header/body evidence. This package is the storage/evidence composition,
  not a replacement of Kaspa database transactions, live synchronization
  or execution of accepted transaction state changes after the pruning
  point. Those later block state transitions remain separate work.

## Replay and storage contract

1. Caller supplies **fresh actual proof-accepted Bridge seed** in Streaming
   from independently trusted proof context (previous module), exact
   already-existing immutable trusted stage path, and independently
   validated attestation bound to exact proof and transcript digests,
   point and root. Caller also supplies independent subsequent context
   authority: proof/trusted/point/root, exact trace digest, expected final
   bundle digest, header context, relay-known status, timestamps, SMT
   readiness, vetted missing headers, body context and exhausted missing
   lists. No trust is inferred from disk bytes or root agreement.
2. `restore_base` calls actual prior trusted-stage bounded no-follow
   reopen, which itself replays the exact persisted KBTRST01 artifact.
   Replays every record through actual prior trusted-data bridge, checks
   exact reconstructed bytes and its opaque independent wire-authority
   gate; actual prior durable-stage verification is the idempotent
   existing-file path, never creating a replacement under private
   single-writer/no-concurrent-path-mutation contract. Releases actual
   prior coordinator only after exact base reread, point and digest match.
3. Trace KBPPST01, little-endian, contains prepare/release ms, count,
   records (kind u8, time u64, three u32 length-prefixed byte parts).
   Supported events: locator inbound plus independent local status
   vector and expected optional outbound; begin headers request,
   headers receive, mandatory header ACK, independent after-headers
   gate and optional antipast request, staging timestamp/point confirm,
   UTXO start request, UTXO chunk/Done receive and expected event,
   next-window continuation, ordered body-batch requested header wires,
   body response/expected hash, batch validation and exhausted-list
   finish. Exact raw protobuf inbound, expected outbound bytes, checked
   phase/order and pin are passed through actual existing coordinator/
   UTXO state machines. Later explicit authority flags are supplied by
   caller and digest-bound, not asserted by this module. Previous
   underlying code bounds/validations remain in force. Events 1–13
   support optional paths according to previous modules; fixture exercises
   normal 16-event transcript, not all optional permutations.
4. At actual CompleteEvidence, `imported_root` and selected pruning point must
   equal independent bound root/point. Actual UTXO artifact is decoded
   using its exact header raw bytes, verifies canonical BlockHash and
   UTXO commitment against actual final historical point in stored
   trusted stage, then actual `pruningimport.inspect_artifact` rechecks
   MuHash, canonical sorted wire and physical snapshot bytes. Snapshot
   is **pruning-point** state; later header/body evidence does not imply
   its UTXOs were advanced to tip.
5. `prepare` returns opaque Prepared (artifact bytes for review only).
   `inspect` checks the combined bundle frame, exact expected digests /
   pin, exact already durable trusted file, full embedded UTXO semantics,
   then replays the entire trusted and post trace and requires byte-for-byte
   same combined bundle and UTXO artifact. No decoder outcome is deemed
   authorization. Independently provided expected fingerprints are
   required on reopen; untrusted hashes cannot authenticate themselves.
6. `publish` checks Prepared by replay, refuses same trusted path, existing
   foreign/corrupt files, and never overwrites; actual Blood stable durable
   write and bounded no-follow reopen replay required before opaque
   Persisted is returned. Exact existing bundle is idempotent. A trusted
   stage alone, incomplete/partial terminal file or malformed replay is
   never final state evidence. `reopen` needs the fresh seed, existing
   exact base and independent context again. A failed durable write or
   readback is CommitUnknown, not authority; reconcile by exact reopen.
   The only activation concept is availability of this final verified
   local evidence value; there is no active database pointer and no real
   consensus operation. Verified UTXO bytes/root/count exposed for offline
   inspection, not a database import function.

Local bundle KBPSNP01 version 1:
ASCII 8-byte magic, u8 version, 32-byte each accepted proof fingerprint,
trusted stage digest, pruning hash, claimed commitment, trace SHA-256;
three u32 LE lengths; exact KBTRST01 trusted artifact, KBPPST01 trace,
KBPPRN01 actual canonical UTXO artifact; trailing SHA-256 of previous
bytes. ≤13 MiB total, ≤6 MiB trace, ≤512 events, ≤2,097,184 bytes per record
part (prior component bounds much tighter in many cases). Snapshot staged
bytes are not a Rust RocksDB format. Strict bounded offline subset only.
Path contract: private trusted directory, stable ancestors, serialized
single writer and no concurrent mutation. Not exclusive/concurrent
create, symlink-ancestor protection or actual power-loss-tested
filesystem; stable write uses prior runtime durability primitive.
Reopening existing bytes establishes exact current readable content
under this contract, not proof of arbitrary external file fsync. True
independent authority claims remain external/unauthenticated assertions
in this lab, not a signature or trusted-consensus implementation.

## Verification

Actual Blood 0.0.22 **4/4 VM, 9/9 native; compiler check pass, lint zero**.
41 independently generated public/synthetic vectors from pinned protoc
outer requests/responses, independent Python SHA-256/CRC32 and prior
independent canonical sorted chunk/image fixtures. Exact golden bundle
5,547 bytes: 2,124-byte trusted stage + 1,899-byte subsequent trace +
1,311-byte UTXO artifact + 213 bytes framing/digest. Actual native
end-to-end prepares and stable publishes, keeps prior trusted file
unchanged, reopens from fresh real proof seed and replays all stages,
matches exact 3-row MuHash/physical image and idempotent retry.

All **5,547 strict-prefix truncation cuts** refuse layout (native).
Six representative native on-disk prefix files refuse reopen and
existing partial file isn't repaired; stage-only/missing/corrupt base
also refuses. These are deterministic simulated interrupted writes,
not physical power loss. Checksum-correct wrong later order, wrong UTXO
request hash, wrong actual full body Merkle contents and incomplete
trace fail actual replay; wrong-point valid standalone UTXO artifact,
mutated physical image with recalculated CRC and combined digest, and
wrong independent point fail cross-stage checks. Explicit absent
external SMT/finality/complete context flags and wrong identities refuse.
No real UTXO or consensus DB data used.

Repeated generation byte-identical SHA-256:
- fixtures.blood: `fe44ad4f83bd4e4b6e7d60c66bb424757da6ef2d27da7c6dd322eb102efff752`
- fixtures.json: `78472f3a5b521190488d516688229f485cc50b09db87145e92deb7aef548728f`

Run `python generate_fixtures.py`, then
`python run_tests.py /path/to/blood vm|native` with dedicated workspace
TMPDIR and staged native clang/LLVM 19. Harness uses actual byte-identical
prior source, deduplicates prior identical canonical header only in
temporary workspace, no dependency download or previous-file edits.

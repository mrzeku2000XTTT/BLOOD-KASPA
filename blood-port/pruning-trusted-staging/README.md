# Pruning trusted-data durable staging bridge (offline)

V0.10 bounded composition of the actual previous
`pruning-point-ibd-coordinator` and `pruning-trusted-data-transport`
modules. No earlier source edits. **No live import, real consensus database,
authenticated network connection or payment operation.**

## Pinned reference and authority boundary

Rusty Kaspa 2.3.0: `protocol/flows/src/ibd/flow.rs`,
`sync_and_validate_pruning_proof`, `ibd_with_headers_proof`,
`IbdType::DownloadHeadersProof` requires V11, checks proof in current
consensus, then verifies historical pruning points and trusted data,
applies proof/trusted blocks in staging, syncs additional headers and
checks staging pruning point/timestamps before committing staging and
continuing SMT/UTXO/bodies. `protocol/flows/src/ibd/{trusted_data,streams}.rs`,
`protocol/p2p/src/convert/{messages,ghostdag,model/trusted}.rs`,
`protocol/p2p/proto/{p2p,messages}.proto` provide the actual
wire→linked-evidence path implemented in the previous module. This package
creates a **local immutable transcript staging artifact**; it is not a port
of Rust consensus staging databases or their commit operation.

1. `start` and `receive_locator` retain actual prior coordinator through
   V11 NoShared locator and proof request. `accept_proof` calls actual
   canonical-header identity/PoW, local structure/comparison and trusted
   defender/context checks in that coordinator. It then independently
   redecodes the accepted level-zero final header and derives the exact
   pruning point/root and proof-root references. Caller cannot pass a
   substituted trusted-stream point/root. The previous proof API still
   requires external proof authentication/DAA/defender context.
2. `proof_binding` computes a content digest over exact accepted defender
   and challenger wire headers/claimed hashes and ordered level rows,
   genesis/current and candidate points, claimed root, relay header/hash/
   work, independent defender digest/DAA witnesses and consensus settings.
   No integrity hash authenticates its own input.
3. `receive` consumes actual raw outer protobuf envelope bytes via the
   previous peerstream decoder; actual previous trusted-wire session checks
   history, metadata chunks/end, full bodies/Merkle roots, header-only
   segment, identity, mandatory entry continuation and Done. Every accepted
   message and emitted continuation is recorded with exact raw bytes and
   monotonic event time. The stricter prior coordinator 120-second trusted
   wait remains enforced rather than widening it to match wire layer's
   240-second cumulative metadata timeout.
4. `inspect_review` replays every recorded envelope through the actual
   wire session, derives linked review and local SHA-256 artifact. This
   is review only, never authorization or proof of external consensus.
5. `prepare` requires a separately supplied independent Attestation,
   bound to exact proof fingerprint, transcript digest, pruning hash/root
   and actual opaque `kaspa.trustedwire.AuthorizedEvidence` produced by the
   actual wire session's authority gate. Requires independent proof (from
   prior coordinator), wire metadata/finality/application readiness and
   external consensus-staging application assertion. It compares entire
   replay and original authorized review: canonical and wire headers,
   each GHOSTDAG score/work/parent/blue/red/anticone field, full body bytes,
   ordered header-only tail and legacy indices, prune/fallback counts.
   Full body arrival order is taken from actual recorded raw envelopes
   and matched back to linked canonical identities and exact body bytes.
   The previous coordinator's boolean gate is populated only from these
   *explicit external assertions* after full typed evidence/binding checks,
   **not** from mere decode success, existence of disk bytes, or a
   synthesized true value. Previous coordinator additionally enforces
   its strict selected-parent/metadata reference/K bounds. The candidate
   advances only on an isolated clone, inaccessible to the caller.
6. `durable_stage` requires prepared candidate, live simulated deadline,
   private serialized single writer/no path races and a matching immutable
   artifact. It uses actual Blood bounded no-follow read, stable durable
   write and byte-identical reopen plus complete stream replay/linked review
   equality. Existing exact artifact is idempotent; foreign, corrupt,
   symlink/unreadable or stale candidate refuses; write/readback uncertain
   is explicit CommitUnknown without releasing candidate. Only successful
   verified readback exposes coordinator and next staging locator. Any
   failure poisons bridge and clears pending evidence. Reopen alone returns
   structural review only, **never** an authorized coordinator.
7. Actual subsequent coordinator stages remain unchanged. Its typed
   metadata gate is intentionally narrower than full upstream metadata
   reconstruction and lacks header-only tail input; the intact tail is in
   the digest-bound transcript, and the external application attestation
   must cover it. Unknown parent fallback/other valid upstream metadata
   can therefore be refused. No production consensus application, proof/
   chain authentication, DAA/finality/SMT, header/body context validation,
   trust-store authentication/signature verification, network retry or live
   import is enabled by this package. A dishonest caller can assert false
   authority with true flags; digest-bound external assertions are not
   cryptographic authentication.

## Artifact format

Local version 1 (not a Rust DB format): ASCII KBTRST01, u8 version,
32-byte proof digest, genesis, pruning point, UTXO commitment, u64 LE
accepted-proof time; u32 LE referenced-root count plus 32-byte roots;
u32 LE event count; each event u8 kind (receive/continuation=0/1), u64 LE
event ms, u32 LE envelope length plus exact raw protobuf bytes; SHA-256 of
all preceding bytes. Expected external stage digest and binding checked on
every inspect/reopen. Canonical reconstruction byte-for-byte verified. No
trust flags persisted into the artifact. Bounds: ≤3 MiB total, ≤264 events;
≤2 MiB proof digest input, actual existing bounded proof/header/body/wire
caps retained. Existing path check/atomic stable write is create-only
under private single-writer and stable ancestor assumptions, not an
exclusive concurrent-create or DB transaction protocol. A failed durability
operation can leave an artifact visible; caller must reconcile via exact
reopen, not treat presence as a commit of consensus.

## Verification

`python generate_fixtures.py` generates 31 public/synthetic inputs using
actual pinned protoc for inner/outer messages; Python hashlib and
independent length/byte encodings derive exact proof fingerprint and
2,124-byte whole transcript artifact. Public historical genesis and
artificial header/body/UTXO values from prior independent oracle kept;
synthetic narrowed proof parameters and near-max artificial declared
target, not network valid proof. Adversarial wrong root/order/full body
artifacts have independently recomputed correct SHA-256, and still fail.

Repeated generation byte-identical SHA-256:
- fixtures.blood: `6042a2dc54879c1b5d6029e3bc66d5d6368536459923bc4811fe596d2289f48a`
- fixtures.json: `c63ecf23dd0b7d0b6439f9785f8651d12b721c03d435cd1217bf09a3ec91bda3`

Blood 0.0.22 **12/12 selected VM, 14/14 native; check pass, lint zero**.
Actual VM/native proof pin derivation, exact runtime transcript replay,
wrong root/body/order, proof/context/authority/digest mismatch, timeout/
interrupt, original coordinator remains in Trusted before publication,
context-incompatible metadata refuses even after stream review.
Native private test confirms stable write/reopen/byte-identical retry,
unprepared/wrong existing/corrupt/stale refusal. After valid staged
release, actual previous coordinator continues through header locator/ACK,
explicit synthetic consensus/SMT gate, actual pruning UTXO stream and
independent MuHash root, canonical body validation to CompleteEvidence;
3 synthetic UTXO rows match. UTXO evidence inspected in memory only,
no second artifact or consensus import published.

Run `python run_tests.py /path/to/blood vm|native` with dedicated workspace
TMPDIR and staged native clang/LLVM 19. Harness composes byte-identical
prior packages, deduplicates only an existing identical header parser in
temporary workspace, and changes temporary manifest only. No previous
source edits or external downloads.

# bloodkaspad-archive-query: native archived node proof command

A real Rust-free runtime entrypoint for the previously verified archive
qualified joint store and cold branch/lane proof query. It reads the
physical accepted archive file and the canonical pinned archive header
source. No duplicate proof generator, no new writer, and no network
transport.

The CLI consumes **binary official KaspadRequest** protobuf, with a
positive uint64 correlation id (field 101) and sole
GetSeqCommitLaneProofRequest (field 1118). Inner request accepts two
fixed 32-byte point/key fields in either order. Duplicate, unknown,
missing, truncated, overlong/noncanonical varints, and out-of-bound
requests refuse. The owner-side adapter resolves the exact original
block hash against the previously sealed canonical archive rows 657
and 660 and calls the existing cold reader unchanged. The same-state
sibling row656 and parent655 are explicitly out of scope.

The existing proof generator reads persisted typed branch and lane
versions, verifies the root and KIP21 sequence in original canonical
header context. This CLI returns official binary **KaspadResponse**
(field 101 same id and field 1119 GetSeqCommitLaneProofResponse),
with exact SMT proof, optional tip/score only if present, payload
context, parent commitment and inactivity shortcut. On refusal, it
returns exit code 2, a specific diagnostic on stderr, and **no**
binary success output. Result stdout is intentionally not decorated
with HTML, logs or simulated success. This is an offline request file
adapter, not a listening gRPC server.

    bloodkaspad-archive-query --archive-skip-pow-only \
        get-seq-commit-lane-proof ARCHIVE_IMAGE HEADERS REQUEST.pb \
        > RESPONSE.pb

    bloodkaspad-archive-query --help

Application capabilities are only filesystem reads, argument access
and process stdout/stderr. The implementation has no call to a
database writer, networking, live authority, wallet, keys or mining.
The underlying archival read uses bounded no-follow regular-file
access. Physical images are immutable throughout CLI verification.

## Reproducible build and test

Use Blood 0.0.22 with appropriate native LLVM/Clang and official
`protoc` (both staged on PATH), Python 3 and Linux isolated
user/network/PID namespaces. First generate `COLD_WORK` with the
previous archive-qualified-smt-cold-proof package's verification
harness and the original complete source checkout. That prior
workspace has exact staging ledger and independent proof-vector JSON,
but this package copies **only** checksum-verified staged input
files, not the compiler DB, outputs or previous physical archive
database.

    python3 verify.py --cold COLD_WORK --work /new/private/work \
      --source /path/to/materialized/archive-source \
      --main /path/to/main-git-checkout-with-e92799b \
      --rust /path/to/pinned/rusty-kaspa \
      --blood /path/to/blood --protoc /path/to/protoc \
      --receipt /path/to/report.json

The harness verifies exact prior cold stage and proof-vector hashes,
and the already-published joint store's exact source ledger on
main e92799b88f240d2413a6d310ac3ae37d7d09b0a5. It checks actual official
schema bytes against Rusty Kaspa v2.3.0
2607c4629fe3eddad4e957247c6955358fc96e04 and the same earlier
materialized source. The sparse newer main repo need not carry the
full pinned original schema tree.

The native sealed writer runs anew on the isolated test workspace
and the two resulting archived images match their independent hashes
before CLI testing. Pure request parser VM/native and full native
executable build are verified. Actual official protobuf compiler
encodes requests, verifies response bytes against independent prior
canonical proof vectors and original archived header/metadata facts,
and decodes the expected messages. Successful binary stdout must
match exact independent official protobuf output. The request suite
includes 40 final-image and 20 original-base processes, positive
maximum uint64 id, all membership/absence terminal types, and exact
refusal controls for malformed requests, explicit archive scope,
future/unavailable blocks, same-state sibling, truncated image, wrong
source and no-follow paths.

This is archival Custom450 (original skip-Proof-of-Work) evidence.
The test proves the actual offline native command and compatibility
of these original RPC message bytes only. It does not make available
current Testnet-10 state, claim current selected chain, authenticate
a current pruning point, start a daemon, execute a public connection,
or establish live synchronization.

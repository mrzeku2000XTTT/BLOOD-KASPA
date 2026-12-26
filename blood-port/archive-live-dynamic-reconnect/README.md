# Bounded native archival P2P reconnect

This is an additive Blood 0.0.22 networking test on the pinned Rusty Kaspa
v2.3.0 protocol v11. The source is the original public Custom450 Devnet archive
with **skip-PoW**, and the previous same-running verified archived state
reader. It is not a public peer client, current history acceptance, proof of
live sync, or cryptographic peer authentication. The local lab identity gate,
Version/Verack/Ready and distinct observed Ping/Pong nonces are fresh protocol
handshakes on actual independent connections; they're not a PKI.

## Correctness boundary

The requester starts with only the original local rows 1–211 plus configured
genesis, validated by the existing sealed Blood archive replay. No expected
remote roster, header, or response is passed to the requester. The actual
sender first receives all 459 upstream proof/trusted/UTXO/SMT/ordinary
messages, validates original depth and virtual state, and binds its verified
original archival state reader. Its on-demand responses are serialized from
sealed verified history, not replayed expected response envelopes. The
requester independently discovers the selected intersection at original row211
via actual locator zooms, requests the score locator and the 112 actual
ancestor headers (4 exact prior-local echoes and 108 unknowns), then requests
only the dependency-ready missing bodies.

The new private Transient cache retains each checked body in memory with the
exact complete header graph and matching transaction-root commitment.
A body must match the next distinct canonical graph ID and header, requested
route, actual body decoder and Merkle root. Retained bytes and transaction
counts are revalidated against the newly received *complete* canonical header
graph on reconnect, even when the first graph digest matches. The cache
does not expose a transferable state capability. Acquired is minted only
after the last successful stream's OK trailers and another complete body
check; it is the existing historical structural evidence type, not an
admission proof. External callers cannot read/write its private body vector
or invoke the private issuer (compiler-negative tests).

Bounds: 128 received headers, 512 graph nodes, 4 MiB cached payload,
8 bodies/request, at most 16 total body requests, two attempts, fresh
monotonically increasing score/body routes (starting 801; never retired-route
reuse). A native gRPC Unavailable during body receive is retryable; wrong
route, duplicate/unexpected body, graph mismatch, other statuses or premature
OK are not. On reconnect a new h2c TCP connection performs the full lab
identity gate and re-fetches the locator/header graph before any cached body
is used. This deliberately bounded test injects Unavailable mid-batch, then
closes the connection and opens another; it doesn't exercise all possible
TCP failure modes. No downloading from public peers, peer advertisements,
current or archival state apply, wallet, signing, or broadcast.

Original isolated evidence ends with the 108 missing ancestors of row320.
Original row319 is not an ancestor of that high block; no complete
chronological state claim is made by this receiver. Durable candidate replay
and separate archival state authority remain distinct existing modules.

## Reproduction and evidence

- SOURCE-SHA256.txt fixes prior exact package/source inputs and original
  protobuf and Rust code. STAGED-SHA256.txt fixes every staged source file,
  preserving previous frozen source packages. Only stage-local changes and
  the three new native cache/receiver/test source files are used.
- generate.py independently regenerates the original local prefix and
  exact application message oracle from the original public archive and
  checked previous independent protoc fixture. It reroutes the requests and
  checks every exact frame with pinned Kaspa protobuf. Verifier oracle bytes
  are never native requester input.
- Run verify.py --blood /absolute/path/to/blood --native --receipt /tmp/receipt.json
  --capture /tmp/actual.json --retain-runtime /tmp/reconnect-run with the
  installed pinned Blood native LLVM19 toolchain and a writable private TMPDIR,
  BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1. Native
  runtime requires user/network/PID namespace isolation with only loopback.
  It does not use a public socket.
- verify_live.py compares actual byte receipts from both native ends to the
  independent exact oracle, verifies official protobuf and unchanged original
  proof/state stores. check_absence.py checks prior significant remote
  envelopes, actual new response envelopes and complete original BlockMessage
  payloads are not embedded in native executables and requester's inputs.
  check_privacy.py builds external compiler-only authority forgery probes
  against an exact staged workspace.
- The larger exact fixture and captured raw receipts are gzip-compressed
  base64 text in the repository. materialize.py --emit /private/output
  verifies and reconstructs original raw JSON bytes; CAPTURE-PINS.json
  and package hashes fix both representations. These are verifier receipts,
  not native source inputs.

## Observed results

All eight real native loopback h2c connections passed the independent exact
wire comparison, with a single verified sender and four independent
requester processes. Each requester used two distinct connections in the same
process, not a prepared remote-body transcript. The complete original archive
state sender remained read-only with all 8 proof files and 35 state files
byte-identical through each connection.

| Actual scenario | First attempt | Fresh attempt | Final outcome |
|---|---|---|---|
| Recover | Unavailable, 11 bodies | Remaining 97 only; fresh routes | Exact 108 bodies/216 transactions, 15 total batches |
| Stale retired route | Unavailable, 11 bodies | Old route 803 on the new request | BodyRoute refusal; no Acquired |
| Replayed prior body | Unavailable, 11 bodies | Previously received body on the new correct route | Body refusal; no Acquired |
| Retry exhausted | Unavailable, 11 bodies | Another 11 then Unavailable | 22 transient bodies; no Acquired |

The positive body and graph commitments match the earlier independently
verified uninterrupted acquisition (not a new archival state):
graph 5601b846d9ddbf2197cd261f6c93575fdca9dc523e5685d6e56b2a09f4902538;
body f23d2edcb302856bfbc42273d73339128aabc01f4852758bfc982662c6f0be9f.
All four cases have real sender/requester raw logs, independent original
protoc validation and per-connection disk parity. The integration run used
the exact separately built native source roles, independent original fixture
regeneration, raw embedding check (171 prior envelopes, 130 fresh response
envelopes, 108 complete original BlockMessage payloads), changed-role
compiler check/lint, VM 3/3 and native 3/3, and three external privacy
refusals. See VERIFICATION.json for exact scope, hashes, per-attempt counts
and compiler diagnostics.

No current-authority or public synchronization claim is made.

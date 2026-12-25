# TN10 post-proof trusted-data wire capture, bounded offline receiver

Goal: remove a concrete raw-wire integration barrier in the native Blood Kaspa
node, between receiving a pruning proof and independently validating trusted
history. This is only the **untrusted capture** step; no peer is contacted,
no outbound request is issued, no durable state is touched, no authority is
created, and no chain admission, signing, wallet or mainnet behavior exists.

## Pinned reference behavior

Official Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`, exact Git-object source SHA256
values in `VECTORS.json` (not the currently checked-out upstream version):

* `protocol/flows/src/ibd/flow.rs`: normal IBD uses un-routed field 40
  RequestPruningPointAndItsAnticone, expects nonempty pruning history whose
  first hash is configured genesis and whose last is the proof pruning point.
  It then performs separate history-finality and consensus checks.
* `protocol/flows/src/v10/request_pruning_point_and_anticone.rs`:
  replies field 47 (history), v11 chunk 66 (nonempty trusted-data metadata),
  67 (metadata done), 51 (block with trusted data), and 37 (done), reusing
  the **request ID as every response ID**. Full pruning-point/anticone blocks
  precede the header-only chain. It refuses a changing pruning point.
* `protocol/flows/src/ibd/streams.rs`: every 99 accepted entries requires
  blank-route RequestNextPruningPointAndItsAnticoneBlocks field 56, including
  an exact 99-entry final batch before Done. Default response timeout is 120s.
* `protocol/flows/src/ibd/trusted_data.rs`: chunks nonempty, metadata cumulative
  receive time 240s and cumulative data <1 GiB. The v11 sender targets 20 MiB
  chunk sizes. This lab deliberately restricts **all** raw frames combined to
  2 MiB, 128 history rows / metadata rows / entries, 512 observed directional
  records, 120s idle with a local 900s total and 240s metadata-end cap.
  These are conservative local review bounds, **not a claim that current
  live TN10 metadata fits or that these are protocol-wide caps**.

The existing typed `kaspa.trustedwire.Session` requires an independently
authenticated ProofPin and rejects nonzero envelope response IDs. This
additional receiver is deliberately separate: do not invent that pin or
normalize/rewrite a peer's raw route to make it pass. It reuses the prior exact
header/body/metadata decoders and preserves exact directional records
(field 40 and 56 outgoing, all others incoming). It accepts normal route 0
and strict equality to a specified nonzero request route. A blank-route
Reject22 is a terminal peer refusal, never success.

## API and what is *not* proven

`start(11, Mode, untrusted_expected_point, exact_field40, monotonic_ms)`
returns an opaque in-memory Capture for structural review. Candidate mode
rejects configured genesis; diagnostic genesis mode refuses all progress
beyond observing the genesis history. `receive` accepts one raw protobuf
KaspadMessage after transport framing (not HTTP/2 or gRPC itself).
`credit` accepts one already-observed exact blank field56 after every 99
entries; it does not send. `finish` is the closed-capture EOF review and
returns an opaque structural Observation only after full valid framing
through Done, not on partial disconnect. Exact observed bytes and counts
are available for a separate authority verifier to reparse. The first full
body's canonical header and transaction Merkle root are checked by the
existing decoder. It checks duplicate IDs and full-before-tail ordering,
but does not claim trusted data is independently correct, complete, current
or connected to a real accepted non-genesis proof. A syntactically empty
chunk list followed by field67 is permitted as in pinned Rust; this does
not make absent metadata valid for consensus. Any error fails closed and
clears the retained capture, leaving no Observation. Unsupported v10/v12 is
refused, not relabeled v11. No generalized receive budget expansion here.

## Reproduction and evidence

Run `python verify.py --blood /path/to/blood --upstream /path/to/rusty-kaspa --verify-vectors --receipt /path/to/receipt.json` with Blood 0.0.22 and
the native build compiler available. It stages byte-identical repository
decoder modules and runs compiler check, lint, real VM and native release
tests. `vectors.py` extracts the exact pinned schema from Git objects,
regenerates independent protoc records, and re-decodes the actual saved
negative control. No external downloads, no network calls and no mining.

The only real history capture is the existing checksum-pinned official
v2.3.0 *isolated configured genesis* daemon's two recorded inbound messages
in `../peer-pruning-wire-sync/ACTUAL-GENESIS-REFUSALS.json`: field 47 with
response ID 73, then blank-route field 22
"local pruning point is genesis f896a303…". The request is reconstructed
from its prior Blood client source (field 40, request ID 73), not claimed
to be a newly captured wire packet. The positive non-genesis-like candidate
examples are synthetic fixtures with independently protobuf-encoded
metadata, headers and bodies, including 99-entry credit boundary; no
independent real non-genesis proof exists in this package. No fake
ProofPin is created. `VERIFICATION.json` records actual compiler/test logs
and exact staged source hashes.

The next legitimate progression requires actual authenticated
non-genesis proof and history/finality evidence, a reviewed resource
strategy for realistic metadata size, bounded live transport after explicit
approval, and independent native consensus verification; this framing
receiver intentionally cannot authorize those steps.

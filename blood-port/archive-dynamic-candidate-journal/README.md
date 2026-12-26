# Durable dynamically discovered candidate observations

Additive **recorded structural candidate** storage for native Blood 0.0.22.
This is separate from both current TN10 state and the actual archive consensus
proof writer. It reuses the frozen `archive-live-dynamic-receiver` original
local proof and private canonical header graph validation, not its live
transport/Acquired issuer. It does not require original row319 companion data,
future header/body rosters, a preconfigured remote target, precomputed expected
response hashes or caller-supplied validity flags.

The original acquisition is actual native isolated v11 archive discovery:
local independently verified original Custom450 Devnet **skip-PoW** prefix
genesis + rows1..211. Its exact prior native recording (not newly received in
this test) has 146 complete canonical envelopes, 26 requests/120 replies, four
zoom steps, 112 headers including four original local echoes, 108 missing full
bodies in 14 dependency-ready batches, 216 transactions. The observed high is
row320. Original non-ancestor row319 was not received, and full chronological
context and archival or current state validation are not granted by this
package. The sole offline prefix type is `CandidatePrefix`, never
`Acquired`, `ArchiveProof` or live authority. Every returned report explicitly
sets `actualLiveReceiveClaim=false`, `currentAdmission=false`,
`archivalStateApplied=false`, `archivalOnly=true`.

## Recorded protocol replay and provenance

A bounded generic observation state machine starts from the previous opaque
`Local`, which independently verifies exact local original body context.
It compares every observed outbound byte vector against a request generated
from the current verified prefix, and rejects noncanonical received
envelopes, mismatched request/response direction, route, locator endpoint,
duplicates, wrong parent graph, header/body mismatch, or bad Merkle root.
It derives locator intersection and zoom progress from local proof membership,
score locator, ordered header chunks, exact high-past minus low-past closure,
and next missing dependency-ready body request directly from preceding
observations. Already local header echoes must match canonical bytes.
It retains actual full validated BlockMessage payloads and canonical headers,
not assertions about those blocks. State machine transitions are transactional;
an invalid delta never publishes valid preceding observations from that delta.

Each edge records incoming/outgoing, exact wire object hash, length, message
field, route and request ordinal. Repeated actual request envelopes may share
one immutable object, while each occurrence retains distinct provenance. The
summary binds exact local source, transcript, phase, raw event byte count,
negotiated root/high/low/score anchor, headers and graph, body prefix commitment,
counts, pending generated request bytes/hash, route and last request ordinal.
Before structural graph closure the report cannot claim completeness.
Body structural validation is not recomputed consensus acceptance or spendability.
A stored candidate cannot issue the live Acquired type, a trusted pruning proof,
or a current validity/status object. Recorded input does not prove remote identity.

## Physical format

- `KBDOB001`: magic8, LE u32 wire length, raw envelope. SHA-256 of entire
  object names `-candidate-object-<digest>`. Maximum one envelope 262,144 B.
- Provenance edge 53 bytes: direction1, object digest32, LE u32 length,
  LE u64 request ordinal, LE u32 field, LE u32 route. Ordered
  `KBDTR001 + localSource32 + allEdges` SHA-256 binds the transcript.
- `KBDGEN01`: magic8, LE u64 revision, local source pin32, previous
  generation32, LE u64 start/end event count and total raw bytes,
  transcript digest32, summary digest32, LE u16 delta edge count, ordered
  new edges, trailing SHA-25632. Complete manifest SHA names immutable
  `-candidate-manifest-<digest>`. Empty revision0; nonempty deltas thereafter.
- `KBDPTR01`: magic8, active manifest digest32, SHA-25632 of first40 B.
  Only `-candidate-active` is replaced. Stage immutable objects and manifest,
  cold replay them completely, compare expected active pointer, then publish
  with the existing Blood stable filesystem primitive. A one-generation
  exact retry is idempotent; stale or divergent retry refuses.
- Fresh reopen requires independently expected active digest. It walks the
  complete bounded manifest chain, verifies content hashes, reconstructs
  the same exact original Local proof and every observed transition from
  actual persisted bytes. It never trusts a saved phase, route, root or count.
  Missing, corrupt, symlink or self-consistently rehashed false provenance
  and summary objects refuse.

Bounds: exact existing prior local proof scope, max 512 event edges, 4 MiB
aggregate raw envelopes, 64 committed generations, 32 observations per delta;
up to 128 headers, 16 body batches, existing 512-node structural graph cap.
The observed actual positive uses 142 unique objects (146 edges), 14 manifests,
one pointer = **157** files, 156,938 raw envelope bytes. The final record pin is
`5b93c11b8e8a1271620254bb55d7b0d04be49321e9a28ee771e06d61302accce`.

## Local CLI

The separate source stage removes the live receiver entry and declared Net
capability. It uses only Fs, Env, Stdio and no network connection.
`--archive-candidate-only` is mandatory. The prefix must be in a private,
serialized single-writer scratch directory.

```sh
journal init /private/scratch/candidates local-prefix.bin --archive-candidate-only
journal advance /private/scratch/candidates local-prefix.bin EXPECTED_OLD_DIGEST observed-delta.bin --archive-candidate-only
journal status /private/scratch/candidates local-prefix.bin EXPECTED_ACTIVE_DIGEST --archive-candidate-only
```

Delta tape `KBDOBS01`, magic8 + LE u16 count, then (direction0 send/1 recv,
LE u32 exact raw envelope length, bytes). Expose read-only opaque prefix,
report, header/block and provenance getters. JSON includes pending generated
request and route, all committed reports and exact edges. Supervised private
`stage-two` and `stage-all` test commands stage immutable objects and,
respectively, all objects + generation before pausing with no active write;
they refuse on stale input, and closing stdin never publishes.

This is local crash recovery of **recorded** transport progress, not a live
socket reconnect. An interrupted in-flight route is preserved exactly; a
new connection with fresh route identifiers needs the separately verified
live transient/requalification logic and a distinct transport transcript.
A malicious writer with the ability to replace all bytes and supply a different
expected active digest is outside the local integrity guarantee; independent
pin/proof binding remains mandatory. No concurrent writer lock, power-loss,
general production DB, external peer, current consensus, key or funds claim.

## Reproduce

`BLOOD=/verified/blood ./test.sh FRESH_SCRATCH LOCAL_PREFIX_BIN`, using exact
prior actual local-prefix source pin and native Clang19 toolchain environment.
The independent oracle uses the previously recorded actual native capture and
official original public fixture metadata to compute **all** expected physical
bytes, proofs of exact provenance edges and intermediate summary pins. It is
not provided to the native journal as a response plan or authority.

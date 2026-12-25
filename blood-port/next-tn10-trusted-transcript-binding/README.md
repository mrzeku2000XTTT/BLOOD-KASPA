# Exact post-proof trusted transcript provenance binding (read-only)

The prior receiver returns an opaque `kaspa.trustedcapture.Observation`
only after actual raw field40 request, valid routed history/metadata/body
records, any exact field56 credit, and terminal field37. Prior receiver
checks real protobuf shape, canonical header and full body Merkle, duplicate
IDs, body-before-tail, sequence/deadline/caps. It **does not authenticate
current consensus history**. The only genuine official TN10 trusted response
captured to date is the configured genesis history followed by Reject22.
No Observation exists for that refusal. Full non-genesis positives here are
explicit synthetic transport fixtures (251-level singleton shape, no
consensus-valid proof).

This package binds already observed raw records, independently parsed
explicit roles, source identities, and a structurally verified proof ID
without replacing the existing receiver/decoders or allowing live adoption.
No actual public request, mining, signing, funds, wallet, database writes
or mainnet behavior is added.

## Runtime API and boundaries

`binding.blood` (namespace `kaspa.trustedprovenance`) accepts the actual
opaque `ProofReview` from the earlier existing proof decoder and actual
opaque `Observation`:
- `identify_proof` hashes exact canonical header table in its observed
  intern order, all ordered 251 level row references, proof point,
  point UTXO commitment, counts/chunks/refs and TN10/v11 profile.
  The ID is structural canonical proof-content binding, not cryptographic
  current proof authority and **not the original raw proof-wire digest**.
  Local cap: 128 unique proof headers, 2 MiB canonical header data and
  8192 refs/chunks. The proof decoder's larger global caps are unchanged.
- `bind_observation(o, proof, scope, declared_event_times, finish, expected)`
  checks exact route, network suffix 10, protocol 11, expected point,
  source-code identity and expected proof ID. Source artifact pin is an
  externally declared nonzero 32-byte pin, not an issuer signature or
  independently discovered source. The supplied expected full binding pin
  must match (no auto-self-authentication is implied).
- Existing Observation does **not retain original historical receive
  timestamps**. The declared event-clock witness contains one monotonic
  timestamp per exact raw record, plus finish timestamp. We replay every
  record and continuation into the original actual receiver with those
  timestamps and compare full opaque result counts/point/route/exact raw
  bytes. This proves the declared sequence meets actual receiver timing
  and bounds; it does not prove the original historical wall clock.
- Existing wire decoders independently reparse each arrived
  `history`, `metadata`, `full body`, `header-only tail` payload in
  its original arrival order. Each header role stores canonical ID,
  SHA256 canonical header bytes and raw header wire, declared UTXO root
  and first direct parent. Metadata includes exact score/work, selected
  parent, ordered blues/reds and raw sparse size entries. Entry roles
  include exact block-wire SHA, full/header-only flag and ordered legacy
  index lists. The first full body and final history header must match
  the exact proof point/root/canonical digest. Every full body needs an
  exact canonical metadata match. No proof pin is invented.
- `FramePin` is (field, outbound direction, raw length, SHA256 exact
  raw protobuf envelope), in original record order; `summary` exposes
  these pins and actual counts and parsed roster. Includes request,
  metadata terminator, every exact credit and terminal Done.
- Structural receipt is opaque, replay-clock-only, current authority
  refused, selected chain not authenticated. An observed header-only
  suffix and raw first direct parents are not proof of selected-chain
  ancestry. A valid but substituted/reordered/truncated stream must
  fail against the separately pinned original binding.

### Separate archive adapter

`archive_binding.blood` belongs in the same package/namespace as
`kaspa.archive_authority`, after the already verified
`next-tn10-trusted-data-consumer`. It calls that **exact independent
consumer** on original raw inner metadata/entry payloads before
reparsing and hashing them. It binds the source archive hash pin, point,
declared root, ordered raw payload hashes and parsed roster hash, exact
historical body/metadata/tail roles, true selected-chain row links and
filtered-roster counts. Positive archive diagnostics are original
Go-reference CustomPruning Devnet skip-PoW archives (K20/F200) with
canonical source transaction bodies, not current TN10. There are no
raw TN10 route/request/credit/history/clock or proof ID claims for
this archive payload projection. The archive receipt explicitly says
no TN10 proof and never allows current authority. Storage must replay
this verification on exactly stored payloads, or compare this exact
opaque receipt and ordered raw pins; old partial archival staging is
not a complete consumer receipt.

## Local versioned hash formats

All digests SHA256. `u64` uses 8-byte little-endian. `blob` is u64
length + bytes; `rows` is u64 count + u64 values; hash vectors are
u64 count + each blob. Type domains are 8 ASCII bytes:
- `KBTNPF01`: network 10, protocol 11, point blob, commitment blob,
  chunks, refs, unique-header count, each ID/canonical blob in observed
  intern order, level count then each ordered level vector.
- `KBTRRS01`: ordered history role count + entries, metadata count +
  entries, full body count + entries, tail count + entries. Each header
  fields: ID/canonical digest/raw header digest/root/first parent
  blobs. Each metadata header role then u64 score, work, selected
  blobs, ordered blue/red vectors, raw anticone-size count + each hash
  blob and u64 size. Entry header then u8 full, block-wire digest blob,
  ordered DAA/ghost index vectors.
- `KBTRTN01`: source-code pin and declared source artifact pin blobs,
  network/protocol/route u64, structural proof ID/point/root blobs,
  receiver counts, declared ordered clocks, finish u64, ordered frame
  pins (u64 count, field u64, u8 outbound, length u64, digest blob),
  roster hash blob.
- `KBTRAR01`: archive-code/source/point/root blobs, same frame-pin
  vector over inner metadata (field66) then entry payloads (field51),
  no outbound entries, roster hash blob, exact archive metadata/body/
  tail/sorted-retained/selected-chain rows/selected-parent rows
  vectors and raw-size/pruned/fallback u64 counts.
- Source code pin: SHA256 of `KBTRCODE` + exact pinned 20-byte
  official Rusty Kaspa v2.3.0 Git commit + SHA256 of the ordered previous
  dependency files in `verify.py`. It identifies the linked source
  revision only, not runtime consensus or provenance authorization.
  Receiver pin `b3bce044fc5c6e23e15bc32c445170d257f8f609849a0f75317fbdf20823429a`.
  Archive pin `01ec04c381a4dbbfb58c44072a43c8b2eaf948032e6a5b77f64e867122b0b776`.

## Verification

`verify.py` pins actual prior capture source, exact fixture bytes from
the existing pinned-protoc V11 receiver fixture, exact original
archive consumer and original source body/protobuf fixture helper.
Independent Python constructs canonical hashes/parsed roles with exact
official proto field numbers and computes every expected digest without
consulting Blood output. It stages the previous verified wire decoder,
projection, archive consumer and byte-identical structural-proof source
prefix from the full previous ProofReview module; unrelated UTXO/SMT
functions are omitted **only in this test harness**, not rewritten or
substituted in production. No parser or local receiver is duplicated
in Blood. The original pinned proof/transport/consumer programs are
unchanged. Prior exact compiled Rust methods verify archive producer/
consumer roster logic (see prior module receipts); the local digest
scheme is new Blood/Python parity rather than a Rust consensus rule.

Reproduce with Blood 0.0.22, native LLVM19 toolchain, existing exact pinned
upstream tree, and official protoc:
```sh
python -B verify.py --rust-root /path/to/pinned/rusty-kaspa --blood /path/to/blood --engine both
```
No network involved. `verification-native.txt` and `verification-vm.txt`
retain exact engine results; source hashes in `SHA256SUMS`.

## Verified scope

| Replay | Exact observed/reconstructed raw records | History / metadata / full body / tail | Independent binding SHA256 |
|---|---:|---|---|
| Native large synthetic receiver | 107 | 2 / 3 / 1 / 99, one exact field56 credit | `1d5a9e317843890db9b3059494b6200fc68b57cae73524b542f2312fe8a1024c` |
| Native + VM small synthetic receiver | 8 | 2 / 3 / 1 / 1 | `75f1e125d5055704bf498f758ce333937acc01f807230aca2871253ead895b5d` |
| Native genuine archive point206 | 127 inner payload records | no live history / 77 / 7 / 43, 67 actual chain edges | `e4b3f93621396d8ef2398996c85912c8808251b879481f7a9b20ae8baad89291` |
| VM genuine archive point1 | 9 inner payload records | no live history / 4 / 4 / 1, 1 actual chain edge | `4221c562cff1883145fd6eec3914ab37c0c64be5e32e0e0150212d42877e0770` |

Full synthetic receiver capture is 23,713 exact raw bytes, small capture
1,873 bytes. Native checks all 107 frame hashes/directions/lengths and 99
observed tail IDs and block-wire digests. Synthetic structural canonical
proof ID for both is
`c42a81a55aba7fb5f158ab9df35f943cc69d44bb19b6dfb1ac1a661e0c319425`.
All positive parsed-role pins independently calculated, including exact
wire/header/metadata/entry context. Valid reordered metadata, changed
metadata selected-parent claim with identical canonical header, truncated
tail accepted by structural capture, distinct complete same-point
opaque structural proof, changed source/code/route/network/clock
witnesses and the actual earlier configured-genesis refusal all tested.
The archive consumer independently accepts reordered metadata membership
but **fresh binding refuses** it against pinned ordered payload digest.
Native **16/16** total; VM **15/15** total; current authority never opens. VM scope uses small
receiver and original 25-row archive only; it does not imply large native
dataset was executed in VM.

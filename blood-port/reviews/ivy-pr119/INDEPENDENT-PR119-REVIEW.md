# Independent Ivy PR119 review: actual native archived transport reconciliation

- Exact base 5585c12404207f883564155785bf525d681a0f80; exact head
  3f08bc5ffdd403765e67e883b63085b80eea0cd4.
- Direct Git-tree comparison: 33 files, all additive, one opt-in
  archive-ordinary-native-peer package. 32 source-manifest checksums,
  all 22 baseline Git blob and 17 locator Git blob+SHA checks passed.
  Independently staged source ledgers match 385 peer / 390 receiver files
  exactly. Both actual scoped patch and source guard match prior.
- Fresh receiver compiler check and one VM/one release-native test pass.
  Three inherited graph manual-for-else lint advice (not zero findings).
  Independent original locator/header event and digest reference exactly
  matched after removing extra wire_hex fields deliberately stripped in the
  published digest-only artifact. Original 321 header hashes, 112 headers,
  exact five chunks/ACKs, 108 missing bodies.
- Fresh requester binary hash exactly matches Ivy's published receipt.
  Fresh producer and provider binaries differ from Ivy's original binary
  pins but match root's independently rebuilt hashes. All 11 public fixture
  inputs exact independently verified SHA+sizes; reused generated public
  original inputs rather than duplicate corpus generation.

## Actual independently repeated native isolated socket evidence

Three distinct actual native processes (producer, same-running archive
provider, independent requester) in private loopback-only user/network/PID
namespace. Actual upstream original v11 archival stream 459 events and
same-running retained source proof/state reader. Downstream:

- v10 candidate-only full acquisition: 146 actual app frames (26 request,
  120 response).
- v11 candidate-only full acquisition: 146 actual app frames (26 request,
  120 response).
- Each full case: locator four zooms, no resets; 112 headers in five chunks
  24/24/24/24/16, 108 missing actual original bodies, 216 transactions.
- Four v11 negative routes: locator-route 2, unknown-intersection 2,
  header-route 14, body-route 26 actual app frames, all correctly refused.
- Independent capture audit: all 336 downstream actual app frames; exact
  native sender/receiver packet bytes and official protobuf shape; all
  43 provider proof/state files unchanged. Fresh capture SHA
  bb4876a8d96c0000fd51322de5e066487fd9fbd528dbc7f5e6c3958653a66a50
  exactly equals Ivy's cited capture digest.
- Separate actual loopback witness verified five malformed-prefix/protocol
  failures before any socket connection (wrong/truncated original
  source in both versions, version12 refusal), plus separate empty-network
  prefix gate.

## Acceptance recommendation

Useful opt-in native archived transport reconciliation; accept only as
the source-only scoped package. Do not replace the stronger canonical
shared locator path with the lab's test-index-specific server schedule.
The real provider is native Blood (not a scripted fixture or original
Rust live node); protocol is scheduled for six connections, not general
protocol negotiation. Actual remote archived sink is immutable; zero
resets, no changed-sink reset proven here. Do not double-count existing
scripted reset work or separate full archival state admission. Runtime
header bounds remain 24 per chunk / 128 cumulative despite larger
structural decoder limits. No current authority, receiver state
application, current storage write, public connection or live sync.

Minor reproduction detail: create the empty run-root directory first.
Publication should preserve digest-only references, not raw captured
wire/fixtures/durable files. Raw evidence stays in private scratch.

# Prior native body provenance review, independent receiver/source binding

This bounded TN10 review consumes the actual prior opaque
`kaspa.bodycapture.Observation` after the raw ordered body request
progression. It does not claim current admitted blocks, a complete
missing-body batch, independent current state, authenticated UTXO,
valid signatures/scripts/covenants, wallet activity, public connection
or synchronization. No new live network operations.

## Source and separate evidence scopes

Pinned official Rusty Kaspa v2.3.0
`2607c4629fe3eddad4e957247c6955358fc96e04`; exact original
`next-tn10-ibd-body-progression/capture.blood` SHA
`5fa41da9a95f4c9407e7abe0a308820764dfdc97045a25791f9b88371ba9f7f5`
owns actual request/response decoding, expected ordered hash lists,
correlated roots, route, timeout/caps, implicit batch completion,
raw record direction/index, full embedded-header checks, and local
same-root split-refusal. No duplicate Blood receiver/parser.

Historical canonical original non-genesis rows are from exact
`tn10-header-bundle-context/public-header-bundle.json.gz`
(SHA `6b31af1832280d1e4c849e82da480234a4e8ad06e4b4563e7de1e95b3ea598ac`)
and earlier hydrated immutable original
`tn10-transaction-evidence/public-body-source.json`
(SHA `14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801`).
Prior source projection is original public REST content, not original
received P2P wire, with recorded exclusion of unsupported/incomplete
projections (no reconstruction of absent transaction bytes). Only four
known original bodies used: rows0/1/2 (7/14/1 original tx) and exact
prior stored target row23 (1 tx). First three match earlier independent
`cli-replay/public-tn10-same-block` canonical body source
and existing body receiver fixture manifest. The native source scope
is exact earlier 24 recorded canonical headers, source pin 19c65ac7…,
prior actual native generation df5c3b9a… from explicit prior
`next-tn10-dag-cli-integration/native-regression.json` receipt SHA
e6844dfd…, not a new live durable re-open.
Actual original earlier local `body23.bin` canonical body image
(SHA `561e8136660f6d96f8e834f62962d0c2fc228a9a0e54a73588cae9fda35bb9f8`,
210 bytes) matched byte-for-byte the source original canonical
transaction sequence and immutable earlier fixture manifest in
native verification. Raw target split and full response envelopes
are reconstructed with pinned official protobuf codec, preserving
exact original body/header. Reduced VM covers one original C header
and one original transaction, separate source pin, no assumed 24-row
generation scope. Source catalogue full pin
`7e97d95fd8212e870367826c3b428365a392262f73169b02f0358db8432604fc`,
reduced C pin `b6ada7bbd1feea2ee422212e3cf54404db34c843969b341ca49775d171e69959`.

The **separate** configured-genesis diagnostic uses original captured
full IbdBlock field13/route23 and split BlockBody field57/route24
from earlier genuine isolated native official reference capture
`peer-sync-checkpoint/fixtures/genesis-capture.json`, SHA
`6f2b0efca7c190fec5860f9c0a1512918a657cef51961f0dfcc1d2082e596f70`.
Prior raw inbound responses are exact recorded bytes, matching
outbound requests reconstructed from prior pinned fixtures. Clock
values used here are replay witness times; no original historic
timestamps inferred. No prior same-connection current-state claim.
Configured genesis is special network configuration, not an ordinary
new header requiring current body/PoW/UTXO admission.

## Body provenance API

`open_body_source` uses independently pinned canonical source body
catalogue, ordered source header IDs/canonical preimages and actual
transaction canonical byte vectors, transaction IDs and full hashes.
Opaque BodySource refuses all but the two known bounded exact source
projections. No cryptographic issuer authentication is inferred from
unkeyed source hash.

`review` takes opaque actual `VerifiedBundle`, exact canonical input
header source rows, opaque BodySource and actual complete bodycapture
Observation. Requires exact source pin for the full24 or reduced
source, verifies candidate canonical header identity against actual
verified bundle and original body catalogue, measured fixed original
nonce PoW passed declared target, retains measured level/hash and
all unresolved ancestry. No known predecessor/processing pruning
status manufactured. Every requested hash and exact response index,
mode/route and raw ordered record is bound in opaque receipt. The
receiver has already decoded and bound each full original body
Merkle; this independent stage compares the exact decoded canonical
bytes, transaction ID and full hash in original order to the pinned
source catalogue for every tx. Transaction root/IDs alone do not
prove spending validity.

- The **split BlockBody has no embedded block hash**. Local matching
  commitment is not unique peer-supplied block identity. Reject
  distinct same-root split claims even across separate response
  routes within the observed scope, and reject any same-root distinct
  known header in the exact verified source catalogue. This stricter
  review policy does not declare equal-root real blocks invalid;
  unknown outside-source root aliases cannot be ruled out. Full-block
  mode structurally embeds exact canonical header, but still requires
  independent actual source/PoW. The deliberately fixed synthetic
  alternate-nonce same-root header can pass full structural capture,
  never original source identity in this review.
- Actual selected-parent comparator uses known committed parent
  headers and fixed-PoW source metadata only when every direct
  parent exists in the source. This is conditional ranking, not
  authenticated accepted history. Rows0/1 lack direct parents in
  capture; row2's conditional selected parent is row0 and row23's is
  row22 (8921b1…). Where existing numeric context has conditional
  local roster, selected parent must match. Current authenticated
  parent, merger-acceptance and complete DAA/PMT remain unavailable.
- Current authority getter always returns CurrentScope. No state
  transition, proof, request initiation, accepted-state storage,
  private keys or network side effect.

`review_genesis` verifies both separately opaque observations of
original configured genesis responses, exact pinned real raw
response hashes/routes, reconstructed request hashes, canonical
genesis header and one identical original coinbase byte sequence,
exact tx ID/full hash and committed Merkle root. Its receipt has
explicit split-no-embedded-ID, actual-prior-raw-responses, current
import false. No ordinary new-header PoW claim.

## Local provenance commitments

SHA256, little-endian u64 count/scalar, blob = u64 length + bytes,
ordered vector = u64 count + elements; local non-protocol digests.

- `KBBDSRC1`: ordered body catalogue count, each canonical header
  hash/preimage, ordered tx count and each canonical byte/ID/full
  hash blob.
- `KBBPRV01`: receiver source-code SHA, exact public body and header
  projection SHA, checked source bundle/catalogue pins, prior24
  indicator. For prior24, includes immutable earlier native
  receipt SHA, generation, earlier fixture-manifest SHA and exact
  body23 file SHA. Then protocol/window/sizes, ordered batches
  mode/route/hash list/expected counts/request indexes; ordered raw
  frame field+direction+time+length+SHA; ordered body role fields
  including source header and expected wire digests, commitment,
  mode/route/response position, measured proof/level, original
  tx IDs/full hashes/canonical digests, optional conditional
  selected-parent, missing parent/frontier vectors and split flag.
- `KBBPGE01`: receiver source-code SHA, exact earlier actual genesis
  capture file SHA, configured genesis ID/header canonical SHA,
  declared transaction root, coinbase ID/full hash/canonical SHA,
  separate full and split raw transcript contexts in their original
  roles with replay times.

Externally expected digest must match; no self-generated proof
authority. Ordered raw frame pins available for exact later durable
replay, not consensus import.

## Independent verification

`verify.py` pins the exact prior decoder source closure, acquisition
fixture and original public body source; checks earlier header and
body source linkage and reserializes each original canonical tx
using the prior independent canonical parser/ID/full hash oracle.
Exact official proto target23 request/split/full fixture output uses
only original canonical bytes (no missing content guessed).
Compiled Rust 1.95.0 executes verbatim pinned
`crypto/merkle/src/lib.rs` original fold/zero-padding and
`consensus/src/processes/ghostdag/protocol.rs` original
find_selected_parent plus `ordering.rs` comparator. Independent known
keyed BLAKE2b branch table supplies only actual branch hash values
for exact five original body roots and reordered negative (not a
claim of compiled full original cryptography). Actual Blood receiver
computes full hash and Merkle and compares original order. The
compiled selected-parent reference uses committed original parent
work values (not independent accepted parent status).

Run with Blood 0.0.22 and native LLVM19:
```sh
python -B verify.py --rust-root /path/to/pinned/rusty-kaspa \
  --hydrated /path/to/exact/hydrated/blood-port \
  --body23 /path/to/previous/capture24/split/consumer/body23.bin \
  --rustc /path/to/rustc --blood /path/to/blood --engine both
```
`--hydrated` is the earlier exact public original body source with
verified source receipt; existing materializer restores only exact
checkpoint source bytes. `--body23` is optional actual previous
preserved file comparison; required pin independently rederived from
the exact original source and prior immutable manifest even without
it. No new networking, signing, mining, funds or active state changes.

## Verified results

Native **3/3** and VM **2/2** actual Blood tests, both source check
passed and zero lint findings. Independent compiled Rust five genuine
original Merkle roots and wrong-order negative; two original known
selected-parent ranks; 24 distinct branch hash known answers.
All verification uses earlier exact source bytes.

| Scope | Body source and exact ordered transaction count | Independent provenance digest |
|---|---|---|
| Native exact prior24 source, reconstructed ordered split batches | A/B/C/target23, 23 total original transactions, 24 fixed-PoW headers, true original recovered body23 byte image | `71231ceaa586cbbcb1165128cc81168306c97e0cac054d600436a4b5123394f9` |
| Native reconstructed full target23 diagnostic | One original target tx, exact source header identity embedded | `c52cb418441135c55ea68819c4fdcb76fc6ac4ca98a6bc61ea977db7aec190ef` |
| Reduced VM original C source | One original fixed-PoW header, one original tx; both direct parents missing | `f07aed30a1b90a2ec6c6ea5634a22a18179917b401adf8c58bcaf7b34cbfb09d` |
| Native and VM, actual earlier configured-genesis split/full raw | One identical genuine configured genesis coinbase transaction, two separate observation roles | `7ed7bfabc66f0b3588ac95f5038a28655fa3c2894da21a017c408dccf5b1275a` |

Every requested block ID, exact canonical tx byte/hash/ID and order,
raw record pin and conditional selected parent checked; actual previous
body23.bin checked byte-for-byte (210 bytes). The native synthetic
same-root split alias via different routes completes the prior
structural receiver but refuses independent review
`.RootAmbiguous`; synthetic alternate full can structurally pass
as its distinct embedded header, but is refused by actual source
identity `.Source`. Wrong expected transcript binding pin refused
in native and VM. Compiled-order negative changes Merkle root; no
current admission authority is created by any passing review.

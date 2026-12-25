# Native local IBD header progression 

A separate read-only literal-localhost ordinary locator/header diagnostic
for an actual persisted current TN10 candidate, not a new node or a
public sync attempt. The genuine fresh official reference's singleton
configured-genesis locator is rechecked against the native node's sealed
local known-body/status authority. The only locally authenticated status
is configured genesis; the archived current candidate remains unknown.

The actual reference receives the canonical initial locator request and
RequestHeaders(low=high=configured genesis). The independently verified
bounded raw header capture must consume the exact request and empty
DoneHeaders; no nonempty headers, chunk credit, antipast, bodies or
current history are claimed. This deliberately does not invoke
ordinary_sync_allowed=true on the existing IBD admission gate. The
same current persisted source/generation/lifecycle/candidate authority is
reopened after transport. No selected current header or UTXO is promoted.

Separate verified archival non-genesis and trusted transcript recovery
tests retain their own exact source scope. They cannot be substituted
for current TN10 history. The previously verified public opt-in path
remains one proof operation and is not changed.

The final acquisition capture source is independently verified and the integrated native reference and reconstructed-archive tests both passed. See the three exact source/verification receipts and prior preserved transport receipts.

## Actual command and separate archived range replay

```text
node --offline-acquire PREFIX ROSTER SHA loopback-header-diagnostic LOOKAHEAD_PIN PORT --genesis-diagnostic-only
node --offline-acquire PREFIX ROSTER SHA offline-header-range-review LOOKAHEAD_PIN FRAME_BUNDLE SHA
```

The nonempty archived range is a distinct offline review. KBNHDR01 is a
bounded file format for exactly one reconstructed range: magic 8 bytes,
u16 LE count, repeated direction u8 (outgoing=0/incoming=1), u32 LE frame
length and raw protobuf frame. Each fixture's monotone replay ordinal is
not an independently observed historical clock. The source-pinned
capture parser must verify exact request45 endpoints, route, complete
nonempty chunks, every mandatory blank42 acknowledgement and terminal
Done43. The runtime additionally binds every header canonical preimage,
hash and previously reverified declared-target PoW to the same persisted
current native source bundle and requires a consecutive direct
single-parent DAA/blue-score chain from low to high.

The fixture uses the real original canonical stable TN10 archive
headers low,a,b,c already present in that exact current capture source;
the protobuf envelopes are reconstructed diagnostic frames, not
observed live peer replies. All four range endpoints/headers remain
unknown to the current local authenticated status store. Even a
complete exact range cannot grant current selected-ancestor authority,
ordinary sync, body fetch or a write. The verification harness exercises
two chunks and mandatory credits, then errors including missing/routed
credit, wrong route and source-present but nonconsecutive headers.

The source-only overlay pins the verified acquisition capture source and
the previous integrated trusted diagnostic source. It leaves all earlier
public proof-only and trusted transport/progression source files
byte-identical. The two independent tests are actual official isolated
localhost genesis locator/empty header range (outgoing bytes matched to
official protobuf, incoming bytes to genuine prior capture), and native
offline reconstructed archived range review plus exact no-write controls.

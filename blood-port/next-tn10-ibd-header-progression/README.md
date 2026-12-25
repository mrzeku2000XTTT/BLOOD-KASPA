# Bounded Blood TN10 selected-parent header progression: raw capture only

Addresses an actual integration gap after trusted/pruning proof receipt in
the independent Blood Kaspa node. No new public peer, socket, request
transmission, signer, state, wallet, mining, full consensus or current
authority. No selected-parent/pruning proof is inferred from this capture.
The Rusty Kaspa kaspa-p2p-lib and kaspa-p2p-flows parity categories are open.

## Exact pinned behavior

Official v2.3.0 Git commit 2607c4629fe3eddad4e957247c6955358fc96e04.
Ten exact Git-object SHA256 values, including schemas, header conversion,
IBD, request flows and consensus sync manager, in VECTORS.json.

* IBD ibd_with_headers_proof invokes ordinary sync_headers from the
  independently accepted pruning point to the negotiated selected parent.
  RequestHeaders field 45 contains lowHash (1), highHash (2), normally
  blank route. The server independently checks ancestry; capture start
  binds the observed raw request to explicit untrusted expected endpoints.
  It does not assert they are independently accepted.
* RequestHeadersFlow responds field41 BlockHeaders, waits for
  RequestNextHeaders field42 after each nonempty chunk, even the
  final one, and finally sends field43 DoneHeaders. All replies echo the
  initial request_id as response_id. antipast_hashes_between explicitly
  excludes low, returns no headers for equal endpoints, includes the
  highest reached chain block last. Thus for a completed range, exact
  high must occur at the final header; no later chunk allowed.
* Optional RequestAntipast field55 is a distinct operation with
  blockHash/contextHash (same nested two-Hash protobuf format),
  sink/relay endpoints, one BlockHeaders then DoneHeaders, no field42.
  Pinned server sorts actual antipast by blue work and bounds traversal
  using consensus data; our structural receiver cannot establish that
  the returned set or its topology is correct, and never claims it does.
  It requires the requested relay present in that one nonempty chunk
  before Done, matching the shape of an unresolved-relay capture.

The prior kaspa.ibd.Session has internal ordinary header ACK and antipast
states, but requires externally supplied consensus gates, accepts only
blank response routes, and does not retain exact raw request/continuation
records or monotonic capture timeline. This module is separate, does not
manufacture those gates, reuses the original exact kaspa.peerheader and
kaspa.peersync decoders, and observes strict correlated raw field IDs,
expected endpoints, high terminal completion, duplicates and explicit
outbound ACK. A strict local continuation may bind a new field45 to the
previous observed high, but only after Done and never by declaring that
previous high admitted. This represents one logical observed transcript
only, not transport connection authentication or peer identity. Every
stored record retains exact bytes, direction and supplied monotonic
capture time; these times are evidence provided by the caller, not a
trusted wall-clock or independent authentication of network history.

## Public archive evidence and source separation

The only actual P2P header response proven in this package is existing
peer-sync-checkpoint/fixtures/genesis-capture.json field43 from separate
checksum-pinned official v2.3.0 isolated configured-genesis daemon, wire
da0200, SHA256
354ca1bc31d8b534c5614197bdd4204cf48dd59eb57b63c56785f25d4fe10673.
Its exact field45 equal-endpoint request is independently reconstructed
from the pinned schema. It completes an empty normal genesis range
on blank route, not a pruning authority. The v10 empty range shape is
separately tested as a fixture (the archived actual capture was v11).

Older TN10 public getBlock /blocks/{hash} projections contained only
incomplete parent levels and fail canonical hash verification (all five
explicitly rejected in the prior fixture source). These are NOT used.
Instead tn10-header-bundle-context/public-header-bundle.json.gz retains
complete historical public header content; independently check the five
previous pinned overlapping rows, serialize canonical bytes from the full
parent lists, independently compute keyed BLAKE2b block hashes, and encode
with original pinned protoc. Four distinct complete header IDs at genuine
historical DAA 658139613–616 form a direct sequence with three
consecutive single-level-zero-parent successors (the low header itself
has two level-zero parents), each DAA/blue score +1. The two archived multi-parent records used for antipast
test vectors demonstrate canonical multi-parent decoding only; the
illustrative antipast route is not an actual independently proven
antipast. All 83 fixtures retain byte hashes; positive reconstructed ranges
are not captured P2P streams, not proof that an archive's selected
parent, historical pruning point, or current state is independently
authenticated or complete. No PoW search or new network request occurs.

## API and local bounds

start(protocol, Mode, expected_low, expected_high, exact_request45, now)
creates an opaque in-memory state. Ordinary mode supports v10/v11,
including configured-genesis diagnostic. PostTrustedCandidate accepts
only v11 non-genesis expected low, without asserting that point is a
validated proof. A false caller point cannot become admitted state.
receive accepts one raw KaspadMessage after transport envelope framing;
ack accepts observed exact outbound blank field42; neither sends.
continue_range accepts next exact request after prior Done only, binds
low to observed prior high, and refuses overlap/repeats; begin_antipast
accepts exact endpoint-bound field55 only after prior Done, then one chunk
and Done/no ACK. finish only after completed requested range(s) and any
chosen antipast; otherwise state fails closed, no Observation. Blank
Reject22 is failure. Opaque Observation getters provide exact chronological
directional records with timestamps, range endpoint/count/route, optional
antipast info, ordered canonical HeaderWitnesses, byte/count totals, and
start/end window. It has no authority or durable edit capability.

Limits: 2 MiB per raw envelope and all raw records combined, 2 MiB combined
canonical header bytes, 1024 unique headers, 512 records, 4 ranges,
120s idle (including local ACK time) and 900s aggregate monotonic time.
These are deliberately conservative capture limits, not protocol-wide
limits. Pinned reference targets 20 MiB chunks and larger live sync may
need reviewed streaming/resource strategy. No live sync promise.

Run python verify.py --blood /path/to/blood --upstream /path/to/rusty-kaspa
--verify-vectors --receipt /path/to/receipt.json with Blood 0.0.22 and
native compiler available. This slim stage verifies byte-identical prior
header-parser snapshots and raw source hashes, regenerates fixture
protoc/actual archived hashes, and runs compiler check/lint/actual VM and
native release tests. It neither requires nor downloads any daemon or
public data. The integrated native loopback caller must derive endpoints
from the same independently sealed current proof/locator context, verify
generation before and after a response, and keep current admission false
until all consensus authority and actual public TN10 synchronization
prerequisites are satisfied.

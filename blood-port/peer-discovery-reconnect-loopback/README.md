# Native bounded local address discovery and actual archival reconnect

Additive Blood 0.0.22 protocol experiment paired with exact pinned Rusty Kaspa
v2.3.0 v10/v11 protobuf. It implements the official canonical address wire
subset and a deliberately isolated, metadata-only destination selector
to exercise new connections and reconnect. There is no public discovery,
external host, public peer, current sync, current-state acceptance, signing,
mining, broadcast, advertisement of requester addresses, or UTXO mutation.
The test uses a private user/PID/network namespace and literal localhost.

## Official protocol details, distinct lab policy

- Pinned protocol/flows/src/v10/address.rs uses un-routed field6
  RequestAddressesMessage with include_all_subnetworks false and no
  subnetwork_id; field1 AddressesMessage contains repeated NetAddress.
  v11 registers those same v10 flows. Both actual native protocol10 and
  protocol11 requester versions exercise this exact wire, with server
  advertises11 and the lower supported version effective.
- Pinned protocol/p2p/src/convert/net_address.rs uses IPv4 4 raw octets or
  IPv6 16 raw octets, uint16-convertible port and timestamp ignored on
  conversion; canonical outgoing address timestamp is zero/not encoded.
  The generic codec accepts canonical 4/16-byte addresses, valid u16 port,
  optional canonical signed-int64 protobuf timestamp bits, and bounds of
  1000 outgoing/2500 incoming addresses. Strict canonical parsing is a
  deliberately narrower adversarial-test profile than a generic protobuf
  implementation: nonminimal or unknown fields are refused. Request codec
  supports canonical includeAll and 20-byte optional subnetwork schema;
  the actual lab accepts only official default request.
- The pinned production Rust AddressManager skips loopback and unspecified
  addresses, maintains up to 4096 addresses and uses failure-weighted prefix
  buckets. This test necessarily inverts that policy to a **local-only**
  selector accepting literal 127.0.0.1, port >=1024, not the seed's own port.
  No IPv6/mapped alternative, public/private LAN endpoint, duplicate endpoint,
  empty list, nonzero response route, invalid canonical message or over-16
  lab candidate list is admitted. The entire address response is rejected
  transactionally if any item is invalid. This is not production address
  manager routing parity, trusted peer authentication, or public discovery.

## Native flow and reconnect

The independently launched native discovery seed binds an ephemeral localhost
port and receives the actual separately-running archive reader's verified
listener port from the test supervisor. The requester receives only the seed
port, requested protocol10/11, and the existing original local source input.
The target archive port is not a requester CLI setting. Both actual P2P
sides negotiate Version/Verack/Ready and dedicated local Ping/Pong, using the
pinned codecs. The seed then sends the exact default RequestAddresses; the
requester sends the exact empty Addresses (no own address advertised) followed
by its own default RequestAddresses. The seed sends the address-list envelope,
which is validated, with no extra data and actual OK trailers. The response
includes the current runtime archive listener; negative responses are explicit
test-only malformed, duplicate, forbidden or misrouted metadata.

The opaque manager records the address response pin, seed source and agreed
protocol and selects destinations deterministically by lowest failure count
then port. One outstanding choice at a time. The status is metadata-only;
no address entry, report or private manager field can create an Acquired or
current authority. The native archived requester then uses the selected
loopback port in the existing exact original graph acquisition. The manager
is consulted again when the actual first stream is unavailable: failure is
recorded, one bounded retry is permitted, another fresh archive identity/Pong
and exact original header graph are required. Any wrong response route,
duplicate body, or exhausted second unavailable retires the entry. On
completion no extra destination can be selected from the completed entry.
The actual archived protocol remains v11, separate from v10/v11 address
exchange. No need to trust a discovered address to authorize a body.

Runtime verification compares actual discovery sender and requester raw
frames against a separately generated official-protoc oracle using the
observed ephemeral archive port, then matches the exact underlying archive
reconnect requests against the prior independently verified original archive
oracle. No expected future body data is delivered to the native requester.

## Reproduction

Run test.sh FRESH_PRIVATE_SCRATCH with verified BLOOD absolute compiler path
and pinned LLVM19 native environment. Native isolated runtime requires Linux
user/PID/network namespaces. No outside network. The script regenerates and
verifies source pins, builds roles, runs VM/native/compile privacy probes,
and performs actual local discovery plus native archived reconnect. The full
2500/2501 address stress must pass natively; pinned VM allocation budget may
refuse that large case, which is recorded rather than called a pass. The
verified run can reuse exact checksum-matching previously built producer and
archive reader roles (unchanged source) to avoid duplicate builds.

See VERIFICATION.json for actual native and independent wire evidence,
CAPTURE-PINS.json for raw/compressed receipt hashes, and materialize.py to
decode the exact compressed full observed capture into private output.

## Observed native verification

The final isolated run passed all **13 distinct discovery exchanges**: 6 v10
and 7 v11 requester handshakes, server advertises11; each actual exchange
contained precisely the official default request, empty requester address
list, requester default request, and seed response. Independent protoc and
both native endpoint raw logs matched every field and byte. The supervisor
confirmed exactly the two expected IPv4 localhost listeners and no other
IPv6 TCP listener, with only lo and no network route to outside.

Four real metadata imports each selected the independently discovered actual
verified archive listener, then exercised two native archive h2c stream
connections, eight in total. On the positive path, the original graph was
requalified after the first actual Unavailable, 11 bodies were retained,
and 97 additional bodies completed exact 108/216 transactions in 15
requests; matching the previous original graph/body commitment. Actual stale
retired route, prior-body replay, and exhausted interruption were refused
and the destination retired, with no acquired candidate. The address manager
selected the actual runtime target on both attempts; no address metadata
issued an archive proof or a current authority. This is the transient retry
integration, separate from the previously verified durable restart module.

Nine native negative address response cases refused and did not attempt
an archive connection: wrong IP length, duplicate endpoint, forbidden
documentation IPv4, port overflow65536, IPv4-mapped IPv6, privileged port80,
empty address list, wrong response route99, and 17-item lab cap overflow.
Every scenario left all 8 original proof files and 35 archived state files
byte-identical. Native sender never advertised requester addresses or contacted
any of the denied endpoints. The archived sender's own verified 459 upstream
messages and existing original depth/virtual/store gates remained unchanged.

Native 6/6, including official 2500 accepted/2501 rejected and send cap.
VM 5/6 passed; exact official large stress alone refused due pinned 64 MiB
VM allocation budget, not an assertion failure. Lint zero findings, inherited
advice only. All three external compiler privacy/type probes refused. No
production routing selection, live full-node or current-state authority claim.

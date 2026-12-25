# Explicit opt-in, offline public TN10 proof-request policy

This is a **pure, non-network capability** design step before a future
public connection is even considered. The existing verified loopback
client continues to accept only its literal 127.0.0.1 endpoint. No public
peer is contacted, no website/DNS lookup is executed by this package, and
no current proof or state import is allowed.

An independently reviewed operator allowlist is represented by the exact
binary `KBTPAL01` format and checked against a separately supplied pin.
A single explicit, canonical numerical IPv4 address must be present in
that bounded allowlist. The discovery module rejects DNS, IPv6, aliases,
ambiguous decimal, private and reserved addresses. The only supported port
is the pinned upstream Testnet 10 default 16211; network tag is exactly
`kaspa-testnet-10`, protocol v11, mode exactly
`public-proof-review-offline`. Budgets are 1000–20000 ms and 128–1048576
aggregate wire bytes; request uses only field48, fixed request route71,
empty payload and no response ID. Extra/enriched/noncanonical/replayed
request bytes and unrelated methods refuse. The plan does not resolve a
name, advertise an address, dial, or grant transmission permissions.

Before enabling a real opt-in transport in a future stage: separately verify
operator authority and the selected endpoint; bind egress to the exactly
approved numeric address and fixed port after confirming the destination;
preserve the existing TN10 version/network handshake checks and keepalive
budgets; use a deadline/aggregate response caps; admit only the typed
bounded proof-stream receipt; re-open the exact current persisted source
and generation after transport; require genuine authenticated consensus
history before even preparing a current state transition. A peer's claimed
identity/agent is protocol metadata, not cryptographic proof of who
operates a host. A hash pin is integrity evidence, not user authorization.

This source depends on the strict discovery/parser module and the existing
canonical Kaspa protobuf envelope codec. No public dial is implemented
here and none of the tests contact a network.

# TN10 public proof source discovery (offline candidate planning)

Kaspa's stable official v2.3.0 reference remains commit 2607c4629fe3eddad4e957247c6955358fc96e04. The eventual independent Blood implementation must interoperate with this genuine TN10 protocol. This package does not connect, resolve, advertise, mine, spend, accept state or authorize a connection.

The exact pinned official TN10 DNS seed configuration is:

* seeder1-tn.kaspad.net
* dnsseeder-kaspa-testnet.x-con.at
* n-testnet-10.kaspa.ws

consensus/core/src/config/params.rs supplies that list. consensus/core/src/network.rs selects TCP P2P port 16211 for suffix 10; no other network or port inherits the TN10 identity. components/connectionmanager/src/lib.rs explicitly resolves (seeder, self.default_port).to_socket_addrs() because DNS has no port. It may parallelize all seeders when many peers are missing, or query until a target is reached. kaspad/src/daemon.rs disables automatic outbound/inbound targets and DNS seeding when explicit --connect peers are provided. protocol/p2p/src/core/connection_handler.rs uses a cleartext Tonic HTTP/2 gRPC channel (http://<address>), MessageStream with gzip support, not a wRPC URL. components/addressmanager/src/lib.rs maintains peer score/prefix buckets and weighted random selection; this bounded one-shot planner does not duplicate continuous peer management.

Actual read-only DNS observations are in official-dns-observation.json. One OS getaddrinfo per official seed (default port, one 8-second bound), all returned temporary EAI_AGAIN/-3 at the recorded date. This is a resolver-side failure, not evidence of empty seed records or absence of peers. No retry, no public dial, no private DNS data was collected. OS lookup API does not expose authenticated TTL; even a successful response would require separately pinned current candidate input, TTL/provenance review, explicit owner authorization, strict numeric egress and actual protocol negotiation before use.

## Blood implementation

- reference_public_route and prefix_bucket faithfully port the pinned networking utility's canonical IPv4/IPv6 decisions. The Rust IPv6 mapped/compatible-to-IPv4 prefix case is preserved for parity. Upstream routability utility is not the initial public egress policy.
- parse_public_ipv4 accepts only canonical four-component dotted-decimal IPv4 with no leading zeros, whitespace, aliases, alternate numeric encodings, hostnames, ports, IPv6 or private/link-local/documentation/CGNAT addresses. Adds stricter multicast/high reserved and special-use IPv4 exclusions beyond the known upstream utility.
- review_candidates accepts at most three distinct exact seed names, 64 addresses per seed and 128 aggregate, max 8 selected candidates from distinct canonical /16 buckets. Unknown or duplicate seed, wrong case-sensitive TN10 profile, empty/invalid/expired TTL, future observation, overflow and too many addresses fail closed. Unsafe addresses count as refused, exact duplicates and prefix repeats are counted. IPv6 is represented for reference utility parity but deliberately not selectable by this first IPv4-only public transport path.
- The resulting roster is private-field typed. select must match an exact selected canonical IPv4 and valid unexpired timestamp, refusing any clock rollback before the previous review. It returns source seed/endpoint/expiry and always transmission_allowed=false. A DNS answer or this value is not authorization, peer authentication, proof validation or any state transition. An independent runtime gate must require user approval, exact unchanged numeric IP, fixed TN10 network, strict caps and no automatic retries/DNS/further advertisements.

## Tests

Run with verified Blood 0.0.22 and native Clang plus recent Rust compiler, exact upstream v2.3.0 source:

    BLOOD=/path/to/blood RUSTC=/path/to/rustc python3 verify.py /path/to/rusty-kaspa

The test harness verifies seven pinned Rust files by SHA-256, compiles unchanged upstream is_publicly_routable, PrefixBucket From, default_p2p_port, and daemon explicit-peer config expressions with minimal inert standard-library CIDR/context stubs. Configuration names and DNS/h2c source statements are checked independently. It executes 148 tests in each engine (including 97 reference IP/prefix vectors, 16 exact daemon config cases, pinned DNS/port assertion, 31 conservative literal parsing and 3 bounded roster tests). The Blood compiler check succeeds and lint reports two non-blocking API-style advices (Copy marker/boolean parameter grouping) on the standalone reference config parity helper, no error findings. Tests are offline; none implements a network resolver or actual peer connection. Exact test output in VERIFICATION.txt.


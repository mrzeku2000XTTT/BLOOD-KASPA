# Testnet 14: native Blood peer version gate

A bounded decision on **one received Version envelope**, not a completed
handshake. A Testnet 14 peer can advertise protocol 10 or 11: the suffixed
network identity is independent of its protocol version. At the pinned
prerelease, the official node advertises 12, keeps 10 and 11 as offered,
caps higher offers at 12, and refuses versions below 10. A differently
named network is refused before inspecting the offered version.

`kaspa.tn14_peer_compat.review_tn14` calls the existing Blood protobuf
decoder directly. It checks the canonical transport IP supplied by the
caller and a bounded peer roster, refuses duplicate identity+IP and self
connections before checking the network, and accepts an already-evaluated
user-agent policy decision. The only positive outcome is
`VersionSelected(n)`. Local roster/IP/ID errors and the strict 512-byte
decoder are intentionally narrower than a complete Kaspa node. No runtime
TLS, sockets, ban list, authentication, Ready exchange, registered v12
flows or IBD are implemented. TN10 code is not changed; its stable
v2.3.0 gate continues negotiating v11 for higher offers. This code does
not grant chain, genesis, transaction, or wallet authority.

## Verification

With Blood 0.0.22, native Clang 19, rustc, Python 3.10+ and protoc:

    python3 blood-port/tn14-peer-compat-lab/test.py PATH/TO/PINNED/RUSTY-KASPA

The harness checks SHA-256 for four exact upstream sources pinned to
[`v2.3.0-tn14.1`](https://github.com/kaspanet/rusty-kaspa/tree/e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff).
It compiles and invokes the **unmodified network-name guard and version-match
arms** from [flow_context.rs](https://github.com/kaspanet/rusty-kaspa/blob/e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff/protocol/flows/src/flow_context.rs#L785-L829).
The Rust harness uses inert flow-registration stand-ins; it does not run
the Rust daemon. The official protoc compiler constructs the actual
Version envelope for every Rust-oracle case. Both Blood engines decode
and re-encode the bytes exactly and check the decision. Additional cases
check rejection order, duplicate versus different transport IP, wrong
local context, non-Version envelopes, and TN10/TN14 separation.

Only ordinary offline fixture inputs are used. Functionality on a live
peer, including any v12 message flow after version selection, is untested.

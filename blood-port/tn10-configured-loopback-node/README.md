# Configured Blood-native local node service

This integration extends the existing unified `kaspa.tn10_native_node.main`
with actual configured listener use. No new daemon, Rust runtime, second
journal, duplicated RPC implementation, or public peer connectivity.
It composes the pure Blood daemon service-binding plan from the prior
review branch with the existing authenticated native lifecycle and dual
P2P/RPC service. Only two explicitly requested, distinct nonprivileged
IPv4 loopback ports (or zero for kernel-selected ports) are accepted.
Everything else is refused before touching the lifecycle. The existing
fixed/dynamic legacy service entrypoints retain their behavior.

On an already initialized, exact locally authorized candidate roster:

```sh
reader --offline-acquire PREFIX ROSTER ROSTER_SHA serve-configured 11 \
  --listen=127.0.0.1:16211 --rpclisten=127.0.0.1:16210
```

After an independently confirmed prior process stop, use
`serve-configured-recover` and append `--prior-process-stopped`. Recovery
uses the same original durable lifecycle, not a bypass. An unclean normal
start is refused. The native service actually binds the requested ports;
zero selects a free local port and the READY message reports the observed
ports. A simultaneous identical fixed port, public/wildcard address,
IPv6, hostname, missing/extra argument and privileged or malformed port
are refused. This deliberately does not implement arbitrary network
service registration, DNS, peer dialing, wallet signing, or current sync.

A truthful integration test exposed that the old native fixture client
required the isolated server advertisement to be exactly v11, even for
an actual v10 server. The narrow stage overlay accepts only v10 or v11
through the unchanged peer identity, same-network and gate checks; the
server still negotiates the lower version. All four v10/v11 client-server
combinations were exercised. Unsupported versions remain rejected.

## Reproduce

Requires pinned Blood0.0.22, staged Clang/LLVM19, protoc3.21.12, Python3,
and the exact pinned public Rusty Kaspa v2.3.0 corpus from
`2607c4629fe3eddad4e957247c6955358fc96e04`. All runtime roles are private
loopback-only isolated processes. The native compiler checks the sealed
port object; an external construction attempt fails at compile time and
is never executed. The 374-file staged-source ledger is verified after
the previous exact unified stage ledger checks. No prior frozen packages
are changed in place. The pure service planner uses no network or file
capabilities. To independently reproduce using the verified compiler:

```sh
BLOOD=/verified/blood PROTOC=/verified/protoc \
  bash test.sh /verified/rusty-kaspa /new/private/scratch
```

## Actual measured evidence

- New local port policy: 1/1 VM and 1/1 native release, full combined
  check clean, zero lint on both native-node and dual; external forged
  LocalBinding compile denial. Independent fresh stage 374 hashes match.
- Same native binary reproduced all 16 exact dynamic acquired generations,
  19 successful / 5 no-write refused acquisition invocations and the
  original generation15, catalogue, checkpoint and four unresolved
  genuine ancestry references. This is bounded recorded evidence, never
  an authenticated current-state proof.
- Five actual configured service runs used explicit and ephemeral ports
  with actual socket state, version negotiation, peer Pong, 65 exact
  independent RPC responses, active roster decoded by protoc and empty
  post-disconnect roster. Each explicit port matched the request. All 12
  invalid preflight calls left every durable file byte unchanged. A real
  occupied RPC-port refusal closed the already opened P2P listener and
  sealed cleanly. Actual SIGKILL of fixed listeners followed by normal
  dirty-state refusal and explicit same-port recovery passed.
- The prior legacy dynamic loopback verifier was rerun on the same binary,
  with 13 more exact RPC replies and real process crash/recovery. All
  non-lifecycle durable bytes stayed unchanged during service testing.
  No public peer, accepted current history, active current UTXO, actual
  mining, wallet activity, funds or external data was accessed.

`VERIFICATION.json` contains sanitized local run results without raw
packets, private paths, operator metadata, materialized fixture copies or
runtime state. The initial v10 test failure and its exact narrow source
correction are recorded rather than hidden as production reliability.

The complete `test.sh` was then run from another fresh stage: same exact
native binary SHA-256 and all 16 generations, 5 configured service runs,
65 configured + 13 legacy exact RPC replies, 12 no-write refusals and
actual crash/recovery repeated successfully.

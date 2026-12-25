# Independent native Blood ↔ official Rusty Kaspa v2.3.0: local h2c transport gate

**Actual mixed implementation evidence, not a synthetic fixture server.** Native Blood client (official Blood 0.0.22 HTTP/2/gRPC implementation) connected to a separate, hash-verified official Rusty Kaspa v2.3.0 Linux amd64 kaspad process over the real pinned P2P `/protowire.P2P/MessageStream` service. Protocol versions **11 and 10** each pass real Version/Verack/Ready and two read-only keepalive nonce roundtrips (150 and UINT64_MAX). The Rust process independently logged flow registration at the exact negotiated protocol and both nonce requests; the Blood process verified exact replies.

No public/live Testnet or Mainnet connection, external peers, real chain data, RPC, mining, transaction relay, signing, keys, wallet, funds, or production state. Each reference initializes fresh disposable local Testnet-10 genesis state and shuts down. This is **only mixed reference peer handshake and keepalive interoperability**, not full node, IBD, consensus or production compatibility.

## Official release provenance

- [Rusty Kaspa v2.3.0 official release](https://github.com/kaspanet/rusty-kaspa/releases/tag/v2.3.0), published 2026-12-16T14:37:03Z; tag resolves to [2607c4629fe3eddad4e957247c6955358fc96e04](https://github.com/kaspanet/rusty-kaspa/commit/2607c4629fe3eddad4e957247c6955358fc96e04). GitHub release asset ID 891032176, published by github-actions[bot].
- Exact public download [rusty-kaspa-v2.3.0-linux-amd64.zip](https://github.com/kaspanet/rusty-kaspa/releases/download/v2.3.0/rusty-kaspa-v2.3.0-linux-amd64.zip). GitHub release API published SHA256 `f5a1c54264bf7f663c71e3bb015b0224f4f02a19df6ef85f19fae68272c0752a` and byte size 49,613,403. Independently recomputed and matched before extraction or execution. Extracted only regular `bin/kaspad` (no wallet, miner or bridge); ELF 42,979,552 bytes and observed SHA256 `1f5a7f21727488f0b579fd996a6b900c228a01a751fd05d9465c79cce4c80899`. The verifier checks both exact hashes/lengths and ELF magic before launch.
- Actual isolated `--version` stdout "kaspad 2.3.0", `--help` stdout begins "Kaspa full node daemon (rusty-kaspa) v2.3.0"; both this release's invocations exited 1 with correct output and empty stderr. Required supported flags are recorded in VERIFICATION.json. Provenance metadata recorded in PROVENANCE.json. Archive and ELF not distributed in this module.
- Local Blood source staging revalidates all 158 upstream official Blood Git object identities, deterministic test-only manifest adaptations, and six prior local codec source snapshots from [peer-grpc-transport](../peer-grpc-transport/README.md). Only the prior verified runtime and our new client are built offline; no unverified dependency builds. Parent source package untouched.

## Isolation and bounded operation

Before **any** reference execution, create a new user/network namespace using Linux unshare. Compare actual namespace ID with outer, require `/proc/net/dev` contains only `lo`, bring that interface up with local ioctl (netlink/ip unavailable in sandbox), require no IPv4 default/external routes and IPv6 routes confined to lo, verify a loopback bind. Revalidate these constraints repeatedly during startup, immediately before/after client and after shutdown. No external socket or route exists in namespace; no host DNS or connection attempt used. Host does not share that loopback. A separate tested preflight also confirmed kernel supports an additional PID namespace/kill-child (not used in the recorded mixed run). The process harness itself uses explicit timeout and process-group termination on failure, and verified clean reference shutdown in all cases.

Actual reference flags (confirmed from verified binary's own help and pinned [args.rs](../../kaspad/src/args.rs) / [daemon.rs](../../kaspad/src/daemon.rs)): `--testnet --netsuffix=10 --outpeers=0 --maxinpeers=1 --nodnsseed --disable-upnp --nogrpc --listen=127.0.0.1:OS_SELECTED_PORT --appdir TEMP --nologfiles --async-threads=2 --ram-scale=0.1 --loglevel=debug`. No connect/addpeer flags, no unsafe RPC, no wallet or mining flags. RPC disabled by flag, no wRPC listener configured. Fresh per-case HOME/XDG/cache/tmp/data dirs and stripped environment (does not inherit KASPAD variables, credentials, proxy variables or user config). Startup readiness is observed via exact local listener in kernel /proc TCP table; any unexpected IPv4/IPv6 listener aborts. No swarm or external service; only reference and client. Both are separate local native processes with distinct PIDs. Startup bound 20s, connect 2s, gRPC call 8s, client wait 15s, clean reference SIGINT shutdown 8s with fallback kill. Native source code only accepts numeric local port, fixes literal 127.0.0.1 and h2c.

## Pinned wire behavior

[Kaspa messages.proto](../../protocol/p2p/proto/messages.proto), [p2p.proto](../../protocol/p2p/proto/p2p.proto), [handshake.rs](../../protocol/p2p/src/handshake.rs), [flow_context.rs](../../protocol/flows/src/flow_context.rs), [ping.rs](../../protocol/flows/src/v10/ping.rs) and [address.rs](../../protocol/flows/src/v10/address.rs) ground this diagnostic. Blood sends one deterministic synthetic Version (v10 or v11; own 16-byte public fixture ID, TN10, disable transaction relay), handles Rust's actual concurrent handshake Version and Verack in either order, verifies advertised v11, pinned kaspad:2.3.0 user-agent prefix, required decoded identity and TN10 gate. It exchanges Ready, two exact Ping/Pong nonce values, and if requested responds only with an empty Addresses list (no addresses disclosed or discovered). No block, transaction, mining or other application messages sent. Closes the long-lived stream locally after proof; does not claim terminal OK trailer from Rust. Official Blood h2c performs real HTTP/2/gRPC, not a raw record imitation.

## Verified results

- Separate startup-only reference viability check: official local daemon listened on 127.0.0.1 in isolated namespace and stopped rc0; isolation receipt in STARTUP-VERIFICATION.json.
- **2/2 independent Rust/Blood actual mixed runs**: native v11 Blood locally connected to official Rust, Rust registered v11; native v10 Blood fresh reference, Rust advertised v11 but registered v10. Both verified remote Ready and exact Pong(150) and Pong(UINT64_MAX), both Rust logs independently report those two received Ping nonces, each client rc0 and each reference cleanly shut down rc0. Exact local ephemeral PIDs/ports, remote user agent/network evidence, log witness booleans and namespace route receipt in VERIFICATION.json.
- Blood source stage check OK, lint 0, pure CLI/version VM **1/1**; native client compiled with verified Blood 0.0.22 and staged Clang 19. No host effects claimed on VM.
- Native binary hash captured in VERIFICATION.json; it and the official Rust ELF/ZIP are deliberately not shipped, only source and provenance/receipts.

## Reproduction (Linux with unprivileged user/network namespaces)

Download the exact official archive linked above (published checksum required). With pinned Blood 0.0.22:
```sh
python3 verify_mixed.py --blood /absolute/path/to/blood
# Explicit local reference launch only if namespace preflight succeeds:
python3 verify_mixed.py --blood /absolute/path/to/blood \
  --reference-zip /verified/path/rusty-kaspa-v2.3.0-linux-amd64.zip \
  --run-isolated --receipt VERIFICATION.json
```
With native linker/Clang configured for Blood and TMPDIR in writable workspace scratch. No downloads at execution, verifier stages official source locally and rechecks release checksum; launch fails closed if isolation unavailable.

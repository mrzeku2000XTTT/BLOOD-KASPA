# Blood-native daemon service binding plan

Composes the already-reviewed daemon configuration parser (its original
`config.blood` is source-pinned and unchanged) with the original Kaspa
v2.3.0 daemon's service-address and registration decisions. It is an
actual native Blood library and CLI, not another network implementation.
Service plans are data only; neither the package nor its dependencies
have network, filesystem, or process capabilities. No listeners, dialing,
DNS queries, database updates, current-network authority or mining.

The original `ContextualNetAddress::normalize` preserves explicit ports
(including zero), uses the correct network-specific default for bare
IPv4/IPv6 addresses, and rejects DNS names. `WrpcNetAddress` supports
lowercase `default` (loopback), `public` (unspecified), and custom literal
address; optional Borsh/JSON registration is accurately separated from
gRPC registration. `--nogrpc` does not suppress optional wRPC service
planning. Connect-only mode sets both dynamic outbound and inbound
limits to zero and disables DNS-seeder policy; `--addpeer` does not.
Original mainnet/testnet DNS-seeder counts (9/3) and empty dev/simnet
lists are reported, not queried. Original service task/broadcaster
constants (2/3) and RPC max client limit are reported as configured.
The original non-TN10 network reports remain configuration only.

## Native entry

```sh
reader bind-plan --cpus=4 --fd-limit=8192 --explicit-args-only -- \
  --testnet --listen=127.0.0.1 --rpclisten=127.0.0.1 \
  --rpclisten-borsh --rpclisten-json=127.0.0.1:0
```

For this command the explicit argument list is sole input. It does not
read KASPAD_* environment or TOML files (including explicit `--configfile`,
which is refused); `inspect` remains separately available for the prior
configuration parser's bounded TOML/env semantics. Bare gRPC uses the
original default; bare Borsh/JSON select `default`. Duplicate scalars,
invalid addresses, unsupported network, ambiguous input and excessive
argument/peer counts fail closed. The library's `plan` accepts the
already-inspected configuration and three optional RPC addresses; no
ported runtime pretends to have bound the plan until a future service
layer actually consumes and tests it. The native executable uses only
Env/Stdio; frozen configuration stage contains pure parser/test sources
without its original filesystem-capable entrypoint.

## Reproduce

Use verified Blood 0.0.22, Clang/LLVM 19, and an exact public Rusty Kaspa
2.3.0 source checkout at `2607c4629fe3eddad4e957247c6955358fc96e04` (or
materialize the verified allowlisted sources using cli-replay's offline
loader). No executable Rust daemon is required. The Python verifier
stages a new private workspace from exact pinned sources, checks the
full source manifest, performs check/lint and VM/native tests, builds
one Blood executable and executes native CLI checks in a fresh network
and PID namespace containing only loopback and no external routes:

```sh
python3 verify.py --blood /verified/blood --reference /verified/rusty-kaspa \
  --scratch /new/private/stage --receipt /new/private/receipt.json
```

## Measured verification

Check passes, lint 0, 8/8 VM and 8/8 native release tests (4 prior
configured parser tests plus 4 new service-planning tests). 58 actual
isolated native CLI process invocations: 40 successful address/registration
plans across the four supported network profiles and 18 typed refusals.
Every positive result matches the independently translated Python oracle,
which extracts port/seed-count constants from the exact pinned Rust
source and checks the original daemon/normalization expressions. This is
not an executed Rust binary comparison or a live daemon startup test.
All CLI calls report no listeners, peer dialing, or database writes;
network namespace verified before and after each call. No cached binary,
raw runtime data, external traffic or authority was published.

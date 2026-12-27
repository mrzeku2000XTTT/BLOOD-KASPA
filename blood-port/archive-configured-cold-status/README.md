# Configured local cold archive peer/status RPC — explicit archive scope

Narrow additive service integration of the actual previously tested immutable scope6 cold archived status source, existing pure daemon configuration parser and exact original service binding planner. No new database, authority or RPC handler; the existing cold RPC per-connection work is mechanically factored into a helper without changing its request/response logic. The original `config.blood` and `binding.blood` are byte-exact prior public source, with pure dependency-only manifests and no Net/Fs effect. The previous configured literal-port pair policy is reused, changing only its explicit Devnet archived configuration and private type namespace. It validates two literal distinct nonprivileged IPv4 loopback ports, or `0` for kernel-assigned ports, with fixed archival profile, zero outbound/discovery/DNS, one inbound and one RPC client, no wRPC, unsafe RPC or optional arbitrary daemon flags. No ambient TOML or env configuration, no current network listener selection. A pure service plan is not permission to serve. Full previous opaque cold source/state proof and generation binding are required **before** either listener is opened.

## Narrow actual configured service

Separate dedicated entry `serve-configured-status` requires `--archive-skip-pow-read-only-copy`, `--scope=custom450-cold-archive-v11`, and both explicit `--listen=127.0.0.1:PORT` and `--rpclisten=127.0.0.1:PORT`. The native process binds both sockets and observes actual local ports. It announces readiness only when both listeners and exact archived proof are valid. One or two bounded **serialized alternating peer/RPC rounds** per process; both sockets exist concurrently, but requests are served serially, not a general simultaneous production daemon. Subsequent unanticipated rounds refuse/timeout. Second bind failure closes first socket. Any proof/source change fails closed; both lanes re-open exact cold candidate, original local source/companion, active state and prior physical generations before and after each connection. The actual previous archive and candidate files are not written. There is no outbound peer dial or route.

The peer lane's explicit private `kaspa-devnet-cold-archive-status-lab` identity (`/BloodColdArchiveStatus:0.0.22/`, protocol11, no address, services0, disable relay) supports only official protobuf Version/Verack/Ready/Ping/Pong exchange using existing Blood peer codec and original gated sequence. A differently scoped current peer identity refuses, and **all** post-keepalive data messages including locator/header/body retrieval, current state, block relay, discovery, transaction submission and pruning refuse without payload. It is intentionally a passive status/keepalive lab, not Kaspa P2P service or a sync participant. Separate native-compatible grpcio P2P client process uses pinned original P2P schema, and the separate archived RPC client uses pinned RPC schema. No schema collision, no new GetBlock implementation, no ordinary header handling or consensus acceptance.

The RPC lane uses the existing exact private generation-pinned native ColdChainArchive `MessageStream` and `ReadStatus` paths: official archived sink hash/blue score and explicit typed current-DAG/count refusals, original custom archive-proof/status schema and summary hash; standard current RPC path refuses. It reuses original cold status request/response parser, payload bounds and current authority checks unchanged. No current virtual/pruning authority, imported consensus, state writes, real funds, mining or current network synchronization.

## Reproduce (source-only)

Use exact prior public `archive-dynamic-locator-cold-status-rpc` frozen 459-file source stage and manifest, and actual previously measured `archive-dynamic-locator-joint/verify_live.py` run with native candidate/cold readers. The prior run must contain actual `joint-receipt.json`, native `store/joint-*` and recorded `cold-work/observed-*` bytes, exact local prefix and local-only row319 companion, not generated equivalent state. The previous native artifact harness checks independent prior object hashes and constructs exact high/inverse read-only copies solely from the actual original immutable native files. All original and copy hashes are checked before and after each connection. None of those runtime artifacts is published here.

Blood 0.0.22, pinned LLVM/Clang19, stable Rusty Kaspa v2.3.0 source 2607c4629fe3eddad4e957247c6955358fc96e04, official schemas, protoc3.21.12, grpcio1.71.0, protobuf5.29.5 and fresh isolated user/net/PID namespace. All listeners literal 127.0.0.1, no external interfaces/default routes. Namespace TCP table observes both exact listener ports simultaneously and readiness/peer/RPC logs prove one native serving PID. Isolated single-process lab, not production concurrency or current-network connection. Rebuild in fresh private scratch:

```sh
python3 "$PKG/stage.py" --repo "$REPO" --rpc-stage "$RPC_STAGE" \
  --rpc-package "$RPC_PKG" --out "$WORK/stage"
(cd "$WORK/stage" && blood --db "$WORK/db" check dynamic-receiver && \
 blood --db "$WORK/db" lint dynamic-receiver && \
 blood --db "$WORK/db" test dynamic-receiver -k 'configured cold archive' --engine vm --timeout 180 && \
 blood --db "$WORK/db" test dynamic-receiver -k 'configured cold archive' --engine native --release --timeout 180 && \
 blood --db "$WORK/db" build kaspa.archive_dynamic.main --release -o "$WORK/dual-status")
OUTER_NETNS="$(readlink /proc/self/ns/net)" unshare --user --map-root-user --net --pid --fork --kill-child=KILL \
 python3 "$PKG/verify_live.py" --rpc-package "$RPC_PKG" --repo "$REPO" --upstream "$UPSTREAM" \
  --prior-run "$ACTUAL_PREVIOUS_JOINT_RUN" --binary "$WORK/dual-status" \
  --run-root "$WORK/live" --protoc "$PROTOC" --grpc-site "$GRPC_SITE"
```

The private runtime direct CLI form for the verified active archived copy (only with existing exact candidate and KBDJQR01 one-status pin tape) is:

```sh
reader serve-configured-status CANDIDATE_PREFIX JOINT_PREFIX LOCAL211 ROW319 PIN_TAPE 2 \
  --archive-skip-pow-read-only-copy --scope=custom450-cold-archive-v11 \
  --listen=127.0.0.1:16611 --rpclisten=127.0.0.1:16610
```

## Actual native results

Two actual native serving processes with simultaneously observed distinct literal localhost listener sockets. High original row320 (422 UTXOs/109 selected records) uses two explicitly chosen nonprivileged ports, verified exact. Inverse original row211 (203/69) uses two requested port0 allocations, verified distinct actual kernel-assigned ports. Four separate actual peer client process connections and four separate actual RPC connections, 27 independently decoded actual official peer protobuf messages and eight byte-exact independent RPC response envelopes. Both correct keepalive sessions returned matching Pong. Locator request after valid keepalive refused gRPC12, mismatched current network identity refused gRPC3, and standard current RPC path refused gRPC12 with zero payload. High official archived sink/blue + two unavailable-current-statistics typed errors, high two private status protobufs, inverse two private status protobufs. Each round proved peer and RPC served by the very same native PID. All 108 high/156 inverse state-map files, each 157 recorded candidate files, and original physical input stores unchanged. No acquisition peer dials.

12 actual preflight or binding failure controls: wrong scope, wildcard peer/RPC, bare address, IPv6, equal fixed ports, privileged port, leading zero, rejected legacy entry, injected connect option, wrong archive proof, and occupied second RPC port. All 11 invalid arguments/proof cases refuse before listener readiness; occupied RPC test proves the already bound first peer socket closed and the port reusable. No public interfaces. Compiler check PASS, configured policy 1/1 VM and 1/1 native release. Lint no warnings/errors; three inherited graph manual-loop and two nonblocking advice (Copy marker and existing extracted helper's unused fails row, retained for clarity). Native build succeeded; exact 466-file staged source independently reproduced. No new raw archive capture, fixture copies, executable, native database, keys/funds or mutable current authority in this source package.

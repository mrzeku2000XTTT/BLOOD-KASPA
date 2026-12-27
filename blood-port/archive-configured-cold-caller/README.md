# Native scope6 cold daemon read-only status caller

This is the **caller**, not a competing server, peer-negotiation, GetBlock or current-network implementation. Existing `archive-configured-cold-boot` service remains byte-for-byte unchanged. The narrow Blood-native client consumes the service's actual read-only `state-readiness` JSON and separate post-bind `CONFIGURED COLD READY` marker, explicitly scoped to the previously verified original Custom450 skip-PoW scope6 archive. Its purpose is to show the native daemon's real boot state can be consumed safely at the existing local RPC boundary without turning archival readiness into current authority.

## Contract

- Read one regular no-follow file (8,192 byte cap): exactly two complete lines, pre-listener JSON then actual bound-listener marker. Uses the existing independent bounded JSON parser and unique-key checks from `unified-native-readiness-status`, with exact top and nested field rosters, types and source identity checks. No unknown/duplicate key, inferred lifecycle, weakened false flag, coercion, ready-without-marker, malformed source or generation accepted.
- Require explicit launcher's PID and two **distinct** resolved, nonprivileged literal IPv4 loopback ports. Uses the existing native daemon config and service-binding helpers (not a competing port parser). Readiness marker must match supplied PID, both configured ports, exact archive generation/revision and scope. Marker is the local launch contract, **not** proof of a remote process identity. A same-byte public fixture impersonator can satisfy consistency, and the result explicitly says `authenticatedPeer:false`.
- Exact two known original scope6 high/inverse records are generated from existing pinned independent joint-state/candidate oracles plus original upstream archive gzip (not daemon stdout/response snapshots). This special archival lab deliberately does not infer authority or allow arbitrary future generation selection. Other records fail closed pending a different verified source contract.
- Native Blood gRPC client uses one bounded localhost h2c connection, exact private generation-scoped method, fixed request roster, 4,096 byte send/receive message envelope, 8 message/8,192 byte queue bound, 2-second connection and 10-second call timeout. No DNS/arbitrary host/method/payload, credentials or current RPC route. The parent must already run the actual configured native daemon and satisfy its existing isolated peer round before RPC; this caller does not create/dial P2P.
- `read-status`: verify entire canonical original scope6 status protobuf, independently assemble and hash `KBCSTATUS1` commitment, exact archive generation, UTXO root/count, sequence, selected chain, archived scores, original provenance/source/checkpoint/state/candidate/path pins, recorded data pins and exact inverse status. False current flags 27..31 must remain absent in canonical proto3. Wrong data with a recomputed summary still refuses.
- `read-official`: sends exactly four original official v2.3 protobuf requests on the private archive route (GetSink, GetSinkBlueScore, GetBlockCount, GetBlockDagInfo). Require byte-exact original archived sink hash/blue score and both typed current-stat errors; never accept estimated/current DAG/count fields. Each mode consumes the exact response count and successful terminal stream status before output.
- Readiness file must remain byte-identical through the call. Only after a fully verified response and second no-follow read does the client emit a small structured summary with explicitly false synced/current admission/current active UTXO/current spendability and network-started claims. No raw remote text or arbitrary gRPC diagnostics emitted; failures report safe local code, no stdout result. No data mutation, peer authentication assertion, current authority, signing, spending or current sync.

The launcher stores the first two actual daemon stdout lines verbatim in a regular file (not the growing full log); actual state readiness is pre-listener and marker is post-bind. Example, with resolved actual PID/ports, only after the actual local peer keepalive round:

```sh
blood-cold-caller read-status BOOT_READY_ABSOLUTE_FILE \
 --pid=SERVER_PID --listen=127.0.0.1:ACTUAL_P2P_PORT \
 --rpclisten=127.0.0.1:ACTUAL_RPC_PORT --scope=custom450-cold-archive-v11
# Separate bounded existing peer/RPC round: read-official with the same marker.
```

Exit0 exact archive-only report; exit2 readiness/transport/reply/stale file refusal; exit3 invalid explicit argument. The daemon itself remains previously implemented bounded serialized configured peer/RPC rounds, not concurrently serving production traffic.

## Reproduce

Source-only, uses exact prior staged boot service (468 public source files), existing native compiler Blood 0.0.22/Clang19/LLVM19, stable Rusty Kaspa original public source commit 2607c4629fe3eddad4e957247c6955358fc96e04, protoc3.21.12 grpcio1.71.0 protobuf5.29.5. This package does not publish raw archive state/captures, private files, generated byte dumps or binaries. Use the actual previous private measured native durable joint run from `archive-dynamic-locator-joint/verify_live.py` (with `joint-receipt.json`, `store/joint-*`, `cold-work/observed-*`, `local-prefix.bin`, `local319-archive.bin`), actual previous compiled `archive-configured-cold-boot` executable, and source packages for configured and cold-RPC oracles. The inherited actual native original/copy checks validate every physical object before/after. No public network; fresh isolated user/net/PID namespace, only lo, no external routes.

```sh
python3 "$PKG/stage.py" --repo "$REPO" --upstream "$UPSTREAM" \
 --boot-stage "$BOOT_STAGE" --boot-package "$BOOT_PKG" --out "$WORK/stage"
(cd "$WORK/stage" && blood --db "$WORK/db" check caller && \
 blood --db "$WORK/db" lint caller && \
 blood --db "$WORK/db" test caller -k 'bounded cold caller' --engine vm --timeout 180 && \
 blood --db "$WORK/db" test caller -k 'bounded cold caller' --engine native --release --timeout 180 && \
 blood --db "$WORK/db" build kaspa.cold_caller.main --release -o "$WORK/client")
OUTER_NETNS="$(readlink /proc/self/ns/net)" unshare --user --map-root-user --net --pid --fork --kill-child=KILL \
 python3 "$PKG/verify_live.py" --client "$WORK/client" --boot-package "$BOOT_PKG" \
 --configured-package "$CONFIGURED_PKG" --rpc-package "$RPC_PKG" \
 --repo "$REPO" --upstream "$UPSTREAM" --prior-run "$ACTUAL_PREVIOUS_JOINT_RUN" \
 --binary "$BOOT_BINARY" --run-root "$WORK/live" --grpc-site "$GRPC_SITE" --protoc "$PROTOC"
```

## Actual measured result

Compiler check passed, lint **zero** findings, VM1/native release1 selected test passed. Four actual native client process calls against two separate real native configured archive boot services, two actual existing peer keepalive rounds per service, two exact private status protobuf replies + eight official archive protobuf replies (including four actual typed current-stat refusals). High row320 with 422 UTXOs and inverse row211 with 203 UTXOs independently verified. **31 actual pre-dial refusals** against real loopback socket sentinels. **19 separate real independent local h2c controls**: eighteen refusal cases (all five forged current flags despite recomputed summary, wrong root/provenance/generation despite recomputed summary, wrong summary/ID, duplicate or extra response field/message, empty stream, oversized response, terminal non-OK gRPC, in-flight changed readiness, official wrong sink, fabricated successful current block count); one exact matching public fixture control accepted only with explicit `authenticatedPeer:false`. Every failing native caller produced no stdout report. Every original and valid private physical/candidate copy remained byte-identical and all test sockets closed. No current import/admission, public service or public sync.

Measured actual client binary SHA256 `0f40057fe40db3cda212c304087c5e8637cdabfa4d9f3ba956658f1e3e6789a5`; independent actual build may generate a different binary digest. Exact 176-file staged source ledger checked by `stage.py`; detailed measured receipts are in `VERIFICATION.json`.

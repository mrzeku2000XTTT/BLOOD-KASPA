# Cold archive startup and explicit verified active generation readiness

This narrow configured **read-only** archived service boots with no caller-chosen generation or query-pin tape. It uses the actual already measured reset-derived original scope6 archive state and recorded candidate, previous native cold source verifier, and existing coupled UTXO/selected-chain durable owner. `select_boot` invokes the previously sealed `ColdArchiveProof` and exact existing `cold_joint_milestones` + `joint_reopen` (checks actual active pointer equality to native proof-derived historical plans, complete prior immutable manifests and their physical typed/map objects, and rechecks pointer). The already existing cold reader independently revalidates checkpoint, original canonical UTXO records, exact original MuHash, sequence, selected metadata, candidate and both map directions; the prior configured local status service consumes only the derived pins. No new authority issuer, fallback scan, injected candidate status, database, current startup or writer. Original candidate generation is the existing independently pinned exact recorded archive candidate, not caller-provided authority. Passing explicit external generation arguments refuses.

The active marker is the only selector: valid high320 active marker with all later inverse-generation immutable files present still selects high320. No highest filename, automatic adoption, recovery publication or pointer rewrite. Verified low initial revision0 (even with staged forward objects) is deliberately partial and refuses service, rather than silently selecting an orphan successor. Missing/corrupt/foreign/self-consistently forged required pointer/object/companion/candidate refuse. The reader is a trusted private supplied archival copy and rechecks its exact pointer/proof before/after each actual local connection, not a general concurrent writer lock, malicious whole-store anti-rollback guarantee, or production crash/power-loss guarantee. Explicit change of just active marker on a separate test copy after readiness causes existing configured process to refuse before first peer bytes; no silent switch into another archived generation.

## Actual native daemon readiness contract

Reuses the common read-only safety suffix verbatim from the pinned actual native `tn10-native-acquisition-node/entry.blood` readiness JSON (`synced=false,currentAdmissionAllowed=false,currentActiveUtxo=false,networkStarted=false,historicalRoutesReplayOnly=true`), and `ReadOnly` origin semantics from existing pinned `tn10-node-startup/startup.blood`. The startup contract does **not** claim a mutable lifecycle or TN10 state: `mode=offline-cold-archive`, explicit `scope=custom450-cold-archive-v11`, `archiveReady`, `phase=ArchiveReadyReadOnly` or `ArchiveBlocked`, `blocker`, separate original archive genesis ID, verified archive generation revision/digest, state and checkpoint, target row/hash, source/proof/path/recorded candidate pins, UTXO root/count, sequence and selected height. Old daemon lifecycle digest/epoch/clean fields and current known status rows are intentionally null; `intentReconciled=false`. Readiness is pre-listener `localListenersOpened=false`, separate from actual `CONFIGURED COLD READY` after both actual configured local sockets have bound. Error JSON includes typed blocker and no archive object/readiness, always old current refusal fields. No writer seal, current status, network synchronization or current state is manufactured.

Two commands (explicit private original Custom450 scope and source paths only):

```sh
reader boot-status CANDIDATE_PREFIX JOINT_PREFIX LOCAL211 ROW319 \
  --archive-skip-pow-read-only-copy --scope=custom450-cold-archive-v11
reader serve-stored-archive CANDIDATE_PREFIX JOINT_PREFIX LOCAL211 ROW319 \
  --archive-skip-pow-read-only-copy --scope=custom450-cold-archive-v11 \
  1 --listen=127.0.0.1:0 --rpclisten=127.0.0.1:0
```

`boot-status`: true read-only command, no listener or writable side effect, one JSON line and exit0/2, invalid argument exit3. `serve-stored-archive`: validates explicit configured local-only port policy before disk preflight, chooses actual proof-bound active status, emits the existing daemon-compatible read-only readiness before actual socket readiness, then invokes unchanged prior configured peer status/official/private archive status RPC service. Existing passive v11 archival-only identity and same-process bounded serialized lane handling only, one/two rounds, no ordinary header/body/locator service, no GetBlock implementation change or outbound peer dial. Source scope cannot switch to Testnet10/current/mainnet. This package has no `grpc.Channel` or publication path.

## Reproduce

Prior actual native configured archive status source stage (466 exact files), prior public `archive-configured-cold-status` and `archive-dynamic-locator-cold-status-rpc` packages. Use actual previously generated `archive-dynamic-locator-joint/verify_live.py` output with native candidate and cold readers; real `joint-receipt.json`, actual private measured native immutable `store/joint-*`, `cold-work/observed-*`, `local-prefix.bin`, `local319-archive.bin`. Existing independent object/candidate oracle verifies every original/copy byte; no generated storage state supplied. Exact public Rust stable v2.3.0 reference source 2607c4629fe3eddad4e957247c6955358fc96e04, pinned Blood 0.0.22/LLVM19/Clang19, protoc3.21.12 grpcio1.71.0 protobuf5.29.5. Fresh isolated user/net/PID namespace, only loopback with no external routes. This source-only package ships no raw evidence/generated archive/storage/binary/private data/funds. All corruption/mutation tests use separate authorized private scratch copies of actual prior objects; original measured archive and genuine source pins untouched.

```sh
python3 "$PKG/stage.py" --repo "$REPO" --configured-stage "$CONFIGURED_STAGE" \
  --configured-package "$CONFIGURED_PKG" --out "$WORK/stage"
(cd "$WORK/stage" && blood --db "$WORK/db" check dynamic-receiver && \
 blood --db "$WORK/db" lint dynamic-receiver && \
 blood --db "$WORK/db" test dynamic-receiver -k 'archive boot error' --engine vm --timeout 180 && \
 blood --db "$WORK/db" test dynamic-receiver -k 'archive boot error' --engine native --release --timeout 180 && \
 blood --db "$WORK/db" build kaspa.archive_dynamic.main --release -o "$WORK/boot")
OUTER_NETNS="$(readlink /proc/self/ns/net)" unshare --user --map-root-user --net --pid --fork --kill-child=KILL \
 python3 "$PKG/verify_boot.py" --configured-package "$CONFIGURED_PKG" --rpc-package "$RPC_PKG" \
  --repo "$REPO" --upstream "$UPSTREAM" --prior-run "$ACTUAL_PREVIOUS_JOINT_RUN" \
  --binary "$WORK/boot" --run-root "$WORK/live" --grpc-site "$GRPC_SITE" --protoc "$PROTOC"
```

Original current authority flags are always false; previous actual physical state remains read-only. This is original Custom450 skip-PoW historical archive, not current sync, production readiness, release-grade daemon or current UTXO status. Native compiler check, selected boot contract tests VM1/native1 passed; no new lint findings (five inherited existing nonblocking advice). Native 468-file staged source checksum reproduced. No public peer, signing/funds or current writes.

## Measured result

Final exact native build: **16 actual readiness/preflight calls** (three true read-only active-generation status successes, eleven typed blocked archive/proof/pre-listener calls, two explicit current-scope/caller-pin option refusals). Exact actual readiness reports in verification receipt, high320 active 422 UTXOs/108 selected height, inverse211 active 203 UTXOs/68 selected height; high with all later inverse immutable objects present still chose stored high. Partial old active row211 78-file forward stage refused instead of selecting orphan high. Required old object missing/corrupt, missing/corrupt/foreign/self-consistently forged active marker, same-byte symlink, missing recorded candidate, wrong local source and wrong local companion refused without opening a listener. Two genuine configured native localhost startups selected exact original high/inverse from active persisted pointer without tape, emitted exact structured pre-listener status then both actual listeners; one prior official peer keepalive and exact original private archive-status protobuf each. A third valid high boot on separate scratch copy was followed by deliberate external test-only change to inverse active marker: existing service refused exit2 before any first peer bytes, unchanged after this external mutation, never silently adopted another generation. Original and all dedicated valid state/candidate copies byte-identical throughout. No public peers, current admission, writes or current sync. Exact stage ledger SHA256 `f712e64bfff8f533282c44dfd35c33d56a48842e0dfb65af4c6b3eabc99d6d17`, measured native binary SHA256 `1c819749ff46390c75ca9798a8e3e529c392589b3dcae1e23723bf0399f356bb`.

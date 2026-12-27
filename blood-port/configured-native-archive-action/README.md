# Actual corrected full native daemon release and isolated explicit archive command

**One fresh source-bound combined Blood native release succeeded.** The earlier stopped disk-budget attempt was preserved, not resumed or reused. Exact 475 corrected Blood source files (9,170,596 bytes, 107-package workspace; source ledger SHA256 `2b6501d23f4540f5f3ed2e6e47d2515734879ec900943fe275e174f2add857ab`) copied to one brand-new private 700MiB hard-capped tmpfs; verified every input source SHA after copy. Parent `/tmp`, original scratch and shared mounts remounted read-only within private authorized user/mount/net/PID namespace; HOME, TMPDIR, XDG, new DB, compiler output and logs exclusively in the cap. No host workspace cache or retained DB writes, no explicit deletion. Original full source owner unchanged. No live network, current adoption, sync, active UTXO writes, wallet or real funds. No new authority.

| Actual lane | Result | Time | Maximum capped usage |
|---|---|---:|---:|
| Exact `build kaspa.tn10_native_node.main --release` | **PASS**, exit0 | 71.787s | 302,759,936 bytes |
| Explicit archive command, same native binary | **PASS**, exit0 | 52.239s | 276,762,624 bytes |
| Existing configured local listener regression | **Partial only / FAIL exit1** due reference include-path error after first exact exchange | 0.603s | 278,032,384 bytes |

Native binary was **4,268,272 bytes**, SHA256 `2743cc94f21b2d75bf0e0e270a6b5c90eddfef18c87dc4fe444613258a0424aa`. The build was under a real enforced tmpfs size 734,003,200 bytes and never hit the conservative 660MiB guard. Lowest measured parent `/tmp` free 4,083,814,400 bytes; lowest host MemAvailable 6,744,436,736 bytes, above required thresholds. No second native build attempted. The tmpfs namespace exited; binary and raw private fixture/data and full archive test receipt are **not retained** or published. `VERIFICATION.json` contains exact summarized actual results, original full ephemeral archive receipt SHA and measured lane/log hashes from captured observations; `observed-sanitized.log` is the captured sanitized outer output. No claim of keeping the raw receipt or binary. `launch_once.sh`/`run_hardcap.py` are the exact actually executed source runner, **do not rerun without separate authorization**.

## What the actual native archive command verified

The source-only 65-package test harness independently validated the archived command source projection, then in explicit **full-owner** mode verified exact actual combined 475-file stage and used the new full native binary. The complete actual isolated harness executed **90 native process calls**, including the exact separately pinned existing writer (3 actual controlled archive generations, verified original file digests). Used pinned original Rust v2.3.0 schema/selected-parent, header/body and storage receipt independent oracles. All command inputs and files in a private fixture tree; whole tree bytes/modes/mtime unchanged by every query/refusal.

- 120 exact V2 NONE selected-chain paths, 60 exact original bounded-coverage typed refusals; 57 exact optional header groups, 99 removed hash instances, 64 strict confirmation trims. No fabricated accepted transaction projections.
- 18 original exact GetBlock header/body projections, 9 selected-chain V1 reduced paths, 12 existing original reward/color replies, 10 additional typed responses; all stock official protobuf bytes and independent re-encoding checks pass.
- 6 explicit current-scope pin refusals. Current network parity replies count **0** for archive command (correct boundary). Same-root sibling stale pin, 49 additional frontend/limit/filesystem controls including missing/invalid markers/dirs/pins, normalized relative/absolute dir, final-file symlink/FIFO, bad immutable/checkpoint/WAL copies, 16→17 record boundary/duplicate/4097 size/late failure no partial stdout.
- No read-only private tree mutations. Original durable state scope remains 222-row archived Custom450 fixture, not authenticated current Testnet10 history.

Ephemeral full detailed actual archive receipt SHA256 `52ff2b7b54cf4c9ea0be90bc0dfd57afe7a8a490dd7ea1cc8da81d28269f2dba`; exact summarized metrics available in `VERIFICATION.json`. The runtime harness code is the separate `archive-front-driver-harness-20261227` proposal, manifest `34f894742820fe56e8892d21959954ebb227aa06377da64fdc9581a543df2605`.

## Precisely where existing configured listener verification stopped

Executed existing pinned actual configured local verifier on same newly built native binary and a fresh **private copy** of prior independently verified generation15 fixture files, in loopback-only isolated child PID namespace. Initial native status exact generation/catalog/checkpoint and clean shutdown check passed. All 12 preflight refusals and nonmutation checks precede the reached first exchange; first v11 P2P actual server/client handshake `PEER ACTIVE ... pong=1` and `CLIENT DATA PASS` markers passed. In first real HTTP/2 gRPC query, the existing verifier's exact fixed reply comparison succeeded before independent active-peer-response decode. It then failed at `node-genesis-dual-service/verify_live.py:68` because it assumed the old Blood checkout itself contained `rpc/grpc/core/proto/messages.proto`; that source path is absent. Original pinned Rust checkout separately holds both official schemas.

This is **not full configured regression parity**, nor a claim the daemon failed protocol rules. The active-peer protobuf decode, post-disconnect peer-empty/lifecycle checks, occupied port case, actual kill/recovery, fixed/ephemeral and cross-version scenarios, and final lifecycle check did not finish. No second build/retry, no alternate unverified binary, no combined configured parity claim.

Source-only correction `configured_listener_schema_fix.py` pins exact original configured and dual verifier files, verifies the existing dual module's ROOT is read at exactly one independent stock protobuf include use, pins exact original Rust reference commit and both schema files. For authorized later test, the wrapper loads existing verifier unchanged and rebinds that one loaded private helper module's ROOT to the actual pinned original checkout; no daemon or original verifier edits, no disabled assertions, no substituted fake response or external network. Actual read-only `--check-source` passed; no native listener rerun. The future executable invocation is:

```sh
# Requires freshly rebuilt/source-bound same owner in an explicitly authorized isolated run.
# Actual original configured verifier enforces PID=1; same original outer netns value.
unshare --pid --fork --kill-child=KILL python -B configured_listener_schema_fix.py \
  "$BLOOD_PORT/tn10-configured-loopback-node/verify.py" "$PINNED_RUST_REFERENCE" \
  "$NEW_EXE" "$FRESH_PRIVATE_CONFIGURED_FIXTURE" "$STOCK_PROTOC" "$OUTER_NETNS" "$FRESH_RECEIPT"
```

No configured listener verification completed after the tooling error; no second build. Prior configured source baseline's earlier positive receipts are not attributed to this exact new executable. Actual new native archive action is verified, and its existing current route boundary stays strict.

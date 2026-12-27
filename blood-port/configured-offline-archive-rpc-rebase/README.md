# Configured native daemon archival RPC rebase — source checks only

Latest verified PR124 merged `fcc984b45e66ca376e23ff1c1b3db0698c1bae42`, PR125 merged `5816b4c221bf92e1ea1c3d3c2bf4b27b67c204d7`. Local exact PR125 integration head `f874333523cfecdf7c25ccf083117425e1d1a245`, tree `879fb47af50f71061d9b5bf227eefa76c79c9aeb`, read directly without another checkout. Original Rust pin `2607c4629fe3eddad4e957247c6955358fc96e04`.

## Important correction

The earlier static 105-package proposal used the **pre-configured** 368-file unified stage. It would replace the current configured daemon main/help and workspace. PR111 actually ships the 374-file configured stage from `blood-port/tn10-configured-loopback-node/stage.py`; two additional pure configuration/binding packages plus configured dual client, listener, manifest, native main and workspace must be preserved.

This exact memory-only rebase changed **only** those two outputs of the earlier proposal (configured native main/help and configured workspace), keeping all 101 previous additions and the other two overlays. 85 actual configured packages plus 22 archival additions = **107 unique packages**, 475 expected complete source file hashes. 370/374 configured files remain byte-identical, configured bind/recover and all original handlers/roster retained. The 105 overlay files total 1,418,671 bytes. Exact reversed native entry substitutions recover the configured baseline. Static graph, path and lexical checks: zero missing direct refs, unknown lexical namespaces, duplicate/cyclic dependency warnings. New command is strictly explicit offline Custom450-222 fixture scope and keeps current 4096/16 limits.

No stage or combined DB was created, no compiler/native/VM ran. This is a **proposal**, not verified runtime integration. Do not overwrite original main or apply these staged file changes directly to unrelated repository paths. Keep existing Grok DAA ownership independent. PR124 chain-v2 source is included; PR125 preserved row211 bridge is a different source/physical authority lane, not new Custom450-222 state and not added to the native command.

## Published input references

37 explicit audited package/source ledgers plus pinned original corpus: 756 source-reference checks, all matched, no unresolved/mismatched pins. PR124 public receipt's 211 staged source keys match the original frozen archive ledger exactly, plus separate exact workspace. Actual configured PR111 published stage ledger is SHA bc0b5af3e80007db30b3f6f4b88ea9189e46f2834bc5039486836abc3ea9034f. The 282-entry corpus manifest intentionally omits 266 of those public original files from Blood Git; all match local pinned Rust, 16 tracked match. Legacy `blood-port/wallet/address.blood` is not tracked: verified loader copies exact `blood-port/core-workspace/address/address.blood` (original hash 5220f39990d86a9534267469d9153c96c230b58088f790c5b3f219c9875be8d9). The existing `cli-replay/fetch_public_corpus.py --reference EXACT_LOCAL_RUST` is the offline hydration path for fresh isolated source checkout. Never use fallback URLs or overwrite an existing mismatched file. Do not perform expensive checkout/rehydration merely to repeat a check when exact retained stages are available. See PUBLIC-REFERENCES-SUMMARY.json and reproducible check_public_refs.py; full detailed private direct-reference receipt hash recorded.

## Exact lowest-disk sequence, future execution only

The following commands are prepared, explicitly **not run here**. Prefer existing retained exact stages:
- LEGACY: prior frozen 368 source files (locally `daemon-configured-base-04`).
- CONFIGURED: exact final configured 374 source files (locally `daemon-configured-final-stage-04`).
- QUALIFIED: retained chain-v2 211 source files and workspace (locally `audit-qualified-chain-v2-rpc-20261227/fresh/rpc`).
- LEGACY_PLAN: prior frozen proposal package `audit-daemon-scoped-rpc-patch-20261227/package` containing `plan_overlay.py`, source + pin ledgers and original proposal.
- REVIEW: this directory, containing configured stage ledger, source plan and helpers.

Paths above describe local development artifacts only. The retained stages are source-only and not binary/compiler DB inputs. If absent, regenerate them only from a verified full source/reference checkout using the exact existing configured stage script and published chain-v2 package stage script (`--blood-port PORT --accepted PORT/receipt-qualified-archive-sequence --join PORT/header-bound-sequence-join --partition PORT/archive-sequence-receipt-partition --prior PORT/receipt-qualified-persistent-index --crash PORT/receipt-qualified-index-crash --query PORT/receipt-qualified-index-query --rpc PORT/receipt-qualified-index-rpc --dispatch PORT/receipt-qualified-node-rpc-dispatch --reward PORT/receipt-qualified-reward-rpc --color PORT/receipt-qualified-color-rpc`; no owner-only). The staged ledger, not a current Git checkout name, is the input identity.

1. Reproduce the exact memory plan with no filesystem stage or compiler:

```bash
python -B "$REVIEW/rebase_configured.py" \
  --legacy-proposal "$LEGACY_PLAN" --legacy-stage "$LEGACY" \
  --configured-stage "$CONFIGURED" --qualified-stage "$QUALIFIED" \
  --configured-ledger "$REVIEW/CONFIGURED-STAGED-SHA256.txt" \
  --plan "$NEW_REVIEW/plan.json" --entry-diff "$NEW_REVIEW/entry.patch"
cmp "$REVIEW/CONFIGURED-PROPOSAL.json" "$NEW_REVIEW/plan.json"
cmp "$REVIEW/configured-entry.patch" "$NEW_REVIEW/entry.patch"
```

2. **Only after coordinating shared disk and receiving the next run go-ahead**, use one new private scratch directory on the shared volume. Check available space and ensure other heavy builds are idle. Historical separate compiler DBs were 72/150MiB; combined cache is unmeasured. The source-only base is 8.7MiB, overlay ~1.4MB. No full Git clone or duplicate combined caches. Use new scratch paths for all outputs; there is no cleanup step.

```bash
mkdir "$NEW_SCRATCH"
python -B "$REVIEW/rebase_configured.py" \
  --legacy-proposal "$LEGACY_PLAN" --legacy-stage "$LEGACY" \
  --configured-stage "$CONFIGURED" --qualified-stage "$QUALIFIED" \
  --configured-ledger "$REVIEW/CONFIGURED-STAGED-SHA256.txt" \
  --plan "$NEW_SCRATCH/overlay-plan.json" \
  --overlay-out "$NEW_SCRATCH/overlay"
python -B "$REVIEW/materialize_verified.py" \
  --configured-stage "$CONFIGURED" --overlay "$NEW_SCRATCH/overlay" \
  --plan "$REVIEW/CONFIGURED-PROPOSAL.json" --out "$NEW_SCRATCH/ws" \
  --min-free-mib 1536 --max-stage-mib 32
```

The helper validates all input/copy hashes and exact output count, refuses nonfresh paths, and does not invoke Blood. It has not been executed. The minimum free threshold is a conservative preflight example, not a reservation or guarantee.

3. **First real check only** using verified Blood 0.0.22, existing pinned Clang/LLVM toolchain, one fresh workspace-specific compiler DB (prior cross-workspace DB reuse was explicitly refused). Ensure DB remains in private scratch. Run sequentially, never public network. Check `df -h .` and database size before and after every command; stop without deleting when shared budget declines. Do not run these until root explicitly schedules the next measured compiler pass.

```bash
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
cd "$NEW_SCRATCH/ws"
unshare --user --map-root-user --net --pid --fork --kill-child=KILL \
  "$BLOOD" --db "$NEW_SCRATCH/db" check archive-fixture-front
# Check free disk before continuing; then same stage and DB:
unshare --user --map-root-user --net --pid --fork --kill-child=KILL \
  "$BLOOD" --db "$NEW_SCRATCH/db" check native-node
# Only if capacity allows, lint archive-fixture-front, qualified-index,
# rpc-parity, native-node; then a targeted pure VM test.
unshare --user --map-root-user --net --pid --fork --kill-child=KILL \
  "$BLOOD" --db "$NEW_SCRATCH/db" test archive-fixture-front --engine vm \
  -k 'vm explicit archive directory normalization and strict scoped pin' --timeout 180
```

A small compile against only archived stage is weaker: it cannot prove configured native package manifest/effects. Full configured check without a real native binary still does not prove runtime. No claim of compilation or integration until measured.

4. **Separately budget native release** only after typecheck/VM and no storage pressure. Existing unified main is `kaspa.tn10_native_node.main`; reproduce all 29 original proposal tests and actual configured prior branch lifecycle/client/port tests, including wrong/symlink final paths, malformed/truncated late records, duplicate IDs, cap tests, equal-root stale sibling, 220→222→221, no mutation and all existing live genesis responses via actual configured native executable and isolated local clients. Reuse exact source-bound writer only (approved fixture writer SHA 12e3d630002e455b11b1dfdbaa7bfd6d806cbcfc299f50f5633fe961197b6ccb). Adapt existing official-schema chain-v2 wire harness only at process invocation: for scoped archived requests invoke new native command `--offline-archive-fixture-rpc DIR PIN REQUEST_FILE --custom450-222-only`. Never route current requests through an archive pin; run actual old configured daemon current-RPC harness separately, not a different prior binary disguised as new daemon. Verify all 14 prior/actual roster responses unchanged. Keep source scope/explicit command and no public peers. No normal runtime DB or wallet activity. 

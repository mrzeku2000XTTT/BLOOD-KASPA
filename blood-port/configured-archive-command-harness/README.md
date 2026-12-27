# Exact 65-package private corrected archive command driver — source-only

No stage, cache, compiler, binary or native process was invoked in this package's verification. The exact 65-package closure and minimal entry/workspace are in the previously published `configured-offline-archive-rpc-footprint-proposal` (`proposal/SEGMENTATION.json` SHA256 `324896879e762c5d93a9ce1274944b94743f26d7fa54bd627f27bf9b5af92fc5`, exact 210 files, 1,828,764 bytes); use its already pinned future-only `make_test_driver_stage.py`, not a second daemon architecture. Corrected full original source ledger `2b6501d23f4540f5f3ed2e6e47d2515734879ec900943fe275e174f2add857ab`, exact 475 and 9,170,596 bytes, checked command SHA `1b06fc7e...` and scoped dispatcher `feac874f...`. `VERIFY-SOURCE-PROJECTION.py` independently read all full and projected hashes without writing a stage, and checked syntax using Python AST only. No network or current authority.

`verify_archive_driver.py` is executable *harness source* for a future isolated actual native process gate. It never compiles, stages source, deletes files, or calls a public peer. Native driver must come from fresh exact 65-package test workspace and actual recorded source-bound compiler invocation; supplying a matching executable SHA plus source workspace does not itself prove the binary was built from those sources. The harness refuses the previously tested chain-v2 executable SHA and requires the exact independently verified prior fixture writer SHA and its three retained file digest sets. It validates the full 210-file projected closure before any invocation, checks independent original schema and source pins and requires run in a network namespace different from operator outer namespace. The optional `--combined-source-manifest` verifies exact full 475-file source owner and tests **only its explicit offline command**; same compiled daemon listener requires separate existing actual network-isolated configured verifier, not this harness. No live sync/current authority. 

Expected process tests (unrun): previous independent original V2 180 paths (120 successful +60 typed coverage refusals, 57 optional header groups, 99 removed hashes, 64 trimmed cases), 12 reward and color replies, plus 18 exact prior GetBlock projections and 9 prior V1 reduced deltas, 10 typed errors, 6 current-scope refusals (zero current parity replies), normalized relative/absolute path, malformed args/pin/marker/directory, request final-file symlink/FIFO/missing/empty/oversized, 16 distinct frames permitted, 17/duplicate ID/4097 bytes/truncated/compressed/late unsupported method refuse no partial stdout. Isolated separate private copies with missing/corrupt/symlink/FIFO catalogue, cp and WAL refuse. Explicit stale same-root sibling proof and exact actual writer input file digests at each generation, all candidate invocations compare entire private tree incl mode, mtime and byte hashes (never read symlink/FIFO). No deletion on completion. Test author must preserve actual raw local data/credentials privately; only sanitized SHA/metrics report may be published.

Run after separately authorized fresh native build and source receipt, with actual paths to the already published prior packages:

```sh
# no materialization/compilation in this script; this is process verification only
OUTER=$(readlink /proc/self/ns/net)
unshare --user --map-root-user --net --pid --fork --kill-child=KILL \
 python -B verify_archive_driver.py --exe "$NEW_EXE" --expected-exe-sha256 "$RECORDED_EXE_HASH" \
 --writer "$EXACT_PRIOR_WRITER" --out "$NEW_PRIVATE_RUN_DIRECTORY" \
 --blood-port "$BLOOD_SRC" --rust "$PINNED_RUST" --prior "$PERSISTENT_INDEX" \
 --query "$INDEX_QUERY" --rpc "$INDEX_RPC" --dispatch "$SCOPED_DISPATCH" \
 --reward "$REWARD_RPC" --color "$COLOR_RPC" --chain "$CHAIN_V2_RPC" \
 --footprint "$EXACT_FOOTPRINT_PACKAGE" --driver-stage "$FRESH_65_PACKAGE_STAGE" --outer "$OUTER"
```

No first successful native run yet. Source-only test matrix, including bounds and original expected response formats, not runtime claim. No Grok DAA or notification work duplicated. Do not broaden to archive acceptance or current listener. 

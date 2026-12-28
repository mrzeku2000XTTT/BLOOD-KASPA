# BK-IVY-RECONCILE-004: per-reader failure isolation in the existing native archive provider

**North Star:** one independent Kaspa implementation in Blood; no Rust-backed node. This additive review is a bounded historical archive transport improvement, **not** a new state owner, live synchronization, current chain authority, production service or full handshake parity.

Exact corrected dependency: [PR #138](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/138) head `afa32f7bef7cfb9c931c9568738e3c2eb2af621b`, architect addendum `8138937488`, correction report `8139056343`. Original BLOOD-KASPA staged source `bda343b8aff0240ca8945ed540eaceb6bd1d2868`; PR138 review base `2324b9d6016d5b546a2940323ca6a0dd97d69d45`; pinned Rusty Kaspa v2.3.0 `2607c4629fe3eddad4e957247c6955358fc96e04`. These are dependency identities; the final PR base/head is assigned separately by the architect's actual review branch.

## Implementation

One production staged file changes: `smt-live-client/peer_service.blood` (corrected prior hash `4aa7dd5090df99c5f2ce43e2c4d73819d7ff84bcf232bc8551cc50341c1cc30c`, new hash `f64ee66ab26a6105f424caa9263374ca7af4b74e1637410602c6222a07b8855d`). Its existing bounded listener, two reader slots, 13 accepts, 90-second reader deadline, 1,170-second total deadline, exact identity-only lab profile and original archive request/validation logic remain. Reader-specific post-Pong refusal, cancellation/drop or timeout retires the owning slot instead of terminating another active reader. A clean terminal requires actual half-close finish, idle archive state and nonempty requests/responses; shared canonical archive integrity errors and authority-check failures remain fatal. Response counts on failed slots are queued-count evidence, not delivery claims. The original 10/11 echo lab restricts 12 and is not general Rust handshake parity (Rust advertises its own 11 and simultaneously negotiates 10 or >=11).

`provider-failure-isolation.patch` directly applies to the corrected source and `reader_terminal_tests.blood` adds six deterministic classifier tests. `requester-gate.patch` changes only the test requester stage, adding a bounded local one-byte barrier after Pong; normal `full` mode remains unchanged. `fault_entry.blood.template` contains no raw locator reply: `stage_bk004.py` generates the **exact compiled and audited** fault-driver source from the first public locator request/response in the independently pinned original fixture, then asserts its SHA256 `d5a8feafc2660979445d0c5db094373f823b505731f6e373cd3eab0147ca16fc`. The one-byte malformed payload is an intentionally invalid synthetic test value. Three-byte empty locator request tags are ordinary protocol literals, not a new archive capture. Reconnect uses the unmodified verified prior native requester binary, not the gated test requester.

`APPROVED-DELTA.json` records four changed/additive Blood paths across the 386/390/392/15-file stages. Every other source file is byte-identical to the corrected PR138 staging. Prior PR138 original ZIP and all old receipts remain unchanged. `PREFLIGHT-HISTORY.json` records the early lint and test-only type refusal before any release build or socket run, both corrected on the final source. No warning or failed fixture is represented as a passed native test.

## Executed evidence

All five fresh application release binaries compiled once on Blood 0.0.22 and LLVM/Clang 19.1.7. Component 8 VM +8 native (exact unchanged 15-file source), final provider check and lint zero, six VM +six native classifier tests, requester 1 VM +1 native, QA check passed. Requester retains three inherited graph advisories and the provider release compiler emitted one LLVM loop-unroll advisory. The newly generated producer binary has a different observed digest despite unchanged producer source; no deterministic binary reproduction claim. Exact fresh artifact digests, source hashes and observed tests are in `NATIVE-BUILD-DIGEST-ONLY.json` (only local output paths projected to `$WORK`) and the independent compact `BUILD-INDEPENDENT.json`.

Two separate fresh isolated Linux net/user/PID namespace suites exited zero, without recompiling the five apps:

| Actual case suite | Healthy | Failure/refusal | Full frames | Partial frames | Bounds |
|---|---:|---:|---:|---:|---|
| Unchanged prior BK003 regression | 6 | 7 pre-Pong | 876 | 0 | 2 slots, 13 accepts |
| New BK004 failure isolation | 6 | 4 pre-Pong + 3 post-Pong faults | 876 | 2 verified locator-only | 2 slots, 13 accepts |

Each new fault was genuinely on the same running provider as a distinct authorized sibling. Both were READY before the fault retired; the gated healthy reader was held until failure. It then completed all **146** exact archive application frames. A fresh reconnect using the original unmodified requester completed the same 146. All six full runs match the original 26 requests / 120 replies including 112 headers, five ACKs, Done and 108 historical bodies. The dropped reader verified one exact original locator request + response before closing without half-close; these **two partial frames are not counted as a successful acquisition**. A malformed post-Pong request received typed InvalidArgument, zero archive replies. The actual timeout used the real existing 90-second provider clock, measured provider age `90,001,958,675 ns` and client age `90,003,948,272 ns`, not a shorter simulated timer. Both runs matched the original 459 upstream event pack and preserved all 43 physical retained proof/state files; every one of the 11 source fixture inputs and 14 copied runtime inputs was rehashed independently. All source/binary bytes remained exact after both runs.

`OLD-REGRESSION-AUDIT.json`, `FAULT-DIGEST-ONLY.json`, `FAULT-INDEPENDENT-AUDIT.json`, and `FAULT-FRAME-DIGESTS.json` are sanitized actual independent evidence, no raw payload, executable, key, process ID or private local path. `POST-RUN-INTEGRITY.json` was written before the separate independent fault audit; the later exact audit supersedes the pending-status text only. `AUDIT-SOURCE-PROVENANCE.json` distinguishes the actual audit from its portable equivalent, rerun read-only to produce byte-identical audit outputs on the same evidence. `PORTABLE-REPLAY.json` records actual source-only stage reproduction and materialized fault-source hash. These are audits of the same process runs, not additional socket tests.

## Reproduce from exact corrected PR138 sources

Obtain the original and corrected PR138 source-only packages at head above, the exact verified Blood 0.0.22 toolchain (with official LLVM/Clang 19), local reference inputs and fixture source via the original published recovery recipe. No remote node is required. Run the original corrected `stage_copy_fix.py` with its original package and recovered source; it produces the corrected `native/{peer,receiver,qa,component}` source-only stages. Recreate the eleven fixture inputs using the original historical source recovery and materialization commands from the PR138 README. Keep historical raw inputs only in a disposable local directory.

Set `PKG` to this directory, `PRIOR` to the original PR138 package, `CORRECTED` to its `copy-derive-review`, `STAGE` to the corrected source-only native stage, `FULL` to the exact hydrated fixture source, `INPUTS`, `PLANS` to regenerated local fixture directories, and `WORK` to a **new** disposable directory. Use an existing verified toolchain path `TOOLCHAIN`.

```sh
python3 -B "$PKG/stage_bk004.py" --corrected-native-stage "$STAGE" \
  --prior-package "$PRIOR" --copy-review "$CORRECTED" \
  --fixture-source "$FULL" --inputs "$INPUTS" --plans "$PLANS" --out "$WORK"
python3 -B "$WORK/build_native.py" --toolchain "$TOOLCHAIN" \
  --approved-delta "$WORK/APPROVED-DELTA.json" --fault-entry kaspa.archive_bk004_fault.main
```

The stage generator rederives every candidate file and regenerates the fault byte expectation only from the exact fixture SHA pins. Fresh compiler directories are created; no verdict cache reuse is permitted. If a compile or lint refusal occurs, stop and retain the actual result; do not substitute old build receipts. The original unchanged component and provider check evidence may be reused within the same actual local build only when the source hash manifests match, as the optional prior checks in the build script verify.

Use the freshly built applications and verified prior corrected requester/negative from PR138. The original requester for reconnect and original negative must hash, respectively, to `13b41b9e775fd23c4366f2a1fd1988445477808557cfd562f4b0e837e434c45b` and `112c18c607111c3e4d72a801c97a012256339da4c183a326407a158749ac8ef3`; the exact same old binary is intentionally used, not a replacement, and its verification/binary must remain local. If a reproduction cannot obtain these exact approved local binaries or the isolation prerequisites, it is blocked rather than permitting an ordinary network or claiming success.

```sh
mkdir -m 700 "$WORK/old-run"
outer=$(readlink /proc/self/ns/net)
unshare --user --map-root-user --net --pid --fork --kill-child=KILL \
  python3 -B "$PRIOR/verify_received_negotiation.py" --fixture-source "$FULL" \
  --negative "$WORK/bin/negative" --outer-namespace "$outer" \
  --producer "$WORK/bin/producer" --server "$WORK/bin/server" \
  --requester "$WORK/bin/requester" --inputs "$WORK/inputs" --plans "$WORK/plans" \
  --run-root "$WORK/old-run" --receipt "$WORK/OLD-ACTUAL-RECEIVED-NEGOTIATION.json" \
  --capture "$WORK/OLD-ACTUAL-RAW-LOCAL.json"
# Continue only after the unchanged regression exits zero. Set ORIGINAL_REQUESTER
# and ORIGINAL_NEGATIVE to the exact above verified local corrected-PR138 binaries.
mkdir -m 700 "$WORK/fault-run"
outer=$(readlink /proc/self/ns/net)
unshare --user --map-root-user --net --pid --fork --kill-child=KILL \
  python3 -B "$PKG/verify_failure_isolation.py" --fixture-source "$FULL" \
  --negative "$ORIGINAL_NEGATIVE" --fault "$WORK/bin/fault" \
  --reconnect-requester "$ORIGINAL_REQUESTER" --summary "$WORK/FAULT-DIGEST-ONLY.json" \
  --outer-namespace "$outer" --producer "$WORK/bin/producer" --server "$WORK/bin/server" \
  --requester "$WORK/bin/requester" --inputs "$WORK/inputs" --plans "$WORK/plans" \
  --run-root "$WORK/fault-run" --receipt "$WORK/FAULT-ACTUAL-LOCAL.json" \
  --capture "$WORK/FAULT-ACTUAL-RAW-LOCAL.json"
```

The optional independent `audit_bk004.py` accepts the exact original prior package and a corrected reference root containing the original `review/PEER-COPY-CANDIDATE-SHA256.json`, `native/bin/requester`, and original verified `run` fixture inputs. With actual local captures, use `--build "$WORK" --run "$WORK/old-run" --actual "$WORK/OLD-ACTUAL-RECEIVED-NEGOTIATION.json" --capture "$WORK/OLD-ACTUAL-RAW-LOCAL.json" --old --prior-package "$PRIOR" --corrected-reference-root "$CORRECTED_REFERENCE_ROOT"` and the equivalent fault paths plus `--summary "$WORK/FAULT-DIGEST-ONLY.json"` and no `--old`. Share digest-only output, never raw captures, process logs, generated state or compiled binaries.

## Limits

Actual H2 setup refusal is not separately exercised by these matrices; isolated malformed post-Pong RPC, connection drop after an exact locator reply, and real deadline are. Tests use historical-only bounded fixtures and synthetic configured identities, not authenticated general peers, current-network synchronization, transaction submission, state authority, production concurrency load or hostile-machine rollback. No completion-score increase, no self-merge, no funds.

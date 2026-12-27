# Reset-aware dynamic archive acquisition to the existing durable scope6 owner

This separate stable archival lab composes the already verified original 320-block dynamic acquisition with the **existing** `archive-dynamic-joint-replay` scope6 owner. No duplicate/new storage engine. The unchanged six owner source files `joint_*` and ten existing typed key/value, persistence and journal files match the original scope6 source-stage checksums byte-for-byte. Only the exact existing original writer entry overlay is applied to the source-bound locator/archival validator stage. Each actual Blood receiver obtains canonical original wire data through a separate independent fixture peer on isolated loopback. The source-only fixture generator reconstructs 321 original canonical IDs and all 146 prior original archive frames. The new reset path starts at old real selected tip313, receives empty narrowed locator reply, renegotiates exact original 320, and then binds original 108 remote bodies / 216 transactions with local sealed prefix and independently pinned original nonancestor row319. `ArchiveProof` is the already sealed actual native historical proof; no new constructor, caller validity or import authorization. Original local319 is never remote or a selected-chain member. The same existing `KBDJMAP1` single active marker binds the exact original 16-shard durable UTXO state and 104-map-page forward/reverse selected-chain state in one generation. Existing scope6 source pin, archive proof receipt, checkpoint pins, state roots and selected-chain map identities are unchanged.

## Actual native commit, process kill and rollback

- Start real reset-aware acquisition: actual original 150 frames. Publish low archive scope6 stage, write all first forward state redo objects and one changed map object, then stop at existing supervised barrier. Actual SIGKILL (exit −9) leaves low marker and **78 exact physical object files**. Old state is readable via a fresh, separately launched proof-requalified process; its 78 files are unchanged.
- A fresh native process reacquires an independent exact original proof (again with reset), resumes staged publication and commits high 320: **108 files**, 422 UTXOs, 109 selected IDs, original 40-entry selected extension. Fresh proof-requalified high read leaves bytes unchanged.
- Wrong local row319 companion refuses before durable owner, with no state mutation. Original already verified archive proof plus existing explicit reverse action returns to low 211, restoring 203 UTXOs and 69 selected IDs with **156 immutable files**, including the active marker. Fresh proof-requalified read confirms inverse. A stale forward request after inverse and corruption of earlier physical joint manifest (on separate copy) both refuse unchanged.
- Original independent scope6 oracle `oracle.json` supplies pinned object SHA256s, not actual state input. Every live durable run checks every actual file at barrier/reopen/commit against the previous independent expected bytes' digests. The original independent Python typed record and MuHash decoders then decode every actual redo image and all 104 map page references across all three committed revisions, independently recalculate original roots and forward/reverse map bijections, and compare complete low versus inverse canonical rows/maps byte-for-byte. No source fixture state is used as writable input. On-disk 155 immutable object hashes plus active pointer match the pinned existing oracle exactly.

| Revision | Row | UTXOs | Selected records | Joint generation |
|---:|---:|---:|---:|---|
| 0 | 211 | 203 | 69 | `f165ccbbfd75293b6ddbf464508450c6febba13b544c54c1bfb4813869a69e73` |
| 1 | 320 | 422 | 109 | `d4a04720577cc1f6b1ce2fb847993d846576c5568ca5a4216ee63ea364a9baa7` |
| 2 | 211 | 203 | 69 | `f208ed0d474ddf306c5d0e503257e0a5668dc93d27b52d1e74febef17e3898d7` |

Original high root `7524f943ed2312e2395236e0b86ce33a59ba7b225a71650a554f0e2f6ea693c1`; original inverse root `77a22f8a1310c90ef3133deaa228c9a40c5f3d8e32afa0acb6ce2620a39c0f38`; same original opaque archive proof identity `fefeac8e31261f343881202a4c9b32727eeae0e5ace363eeab3b6368395a3d04`. Actual 9 native writer processes, 1,338 exact app wire events, one SIGKILL, three writer refusal cases. The other fresh-process status calls above reacquire their historical proof from an isolated peer; they are not no-network reads.

## Actual separate no-network cold reader

The exact existing `archive-dynamic-candidate-journal` writer records actual observed **normal** 146-frame transcript from a newly launched native proof-requalified requester (not the independent prepared expected frames or the longer reset transcript). The independent old candidate state machine rechecks every actual recorded request/reply across 14 native invocations (initialization + 13 deltas), all 157 candidate files and exact historical `CandidatePrefix` generation `5b93c11b8e8a1271620254bb55d7b0d04be49321e9a28ee771e06d61302accce`. Source stage removes the prior live entry. It does not claim new live receive or current authority. Separately compiled existing `archive-dynamic-joint-cold-reader` uses this recorded-only candidate and original local source+companion to reconstruct its **distinct** `ColdArchiveProof`, never the writer type. The no-network native cold reader process (only Fs/Env/Stdio capabilities) opens the actual native reset-derived committed scope6 database after all peer sockets are closed, verifies high and inverse roots, produces pinned status, complete selected-chain page, and 128 canonical UTXO rows; exact records compared to independent native physical decoding. A wrong companion cold refusal returns no JSON and leaves all files untouched. These are two genuine no-network read successes (exit0) and a deliberate negative read, with exact original 108/156 joint state object files and 157 candidate files untouched. No need to reconnect to query them. Current state authority and spendability remain refused.

Only original pinned Custom450 Devnet skip-PoW bounded archival scope, literal fresh isolated Linux user/net/PID namespace and loopback. No current-network write, public P2P, live TN10/mainnet sync, authorized funds/signing, current adoption, sender trust, or production power-loss guarantee. The intentional archival inverse is not an observed current reorganization. Native `check`, selected VM and native-release original scope6 marker guard each 1/1, lint only previous three graph loop advice. All three native builds succeed. No generated fixture copies, object dumps, native binaries, real wallets or private data in this package.

## Exact reproduction

Prerequisites: previously frozen verified `archive-dynamic-locator-resume` stage (427 files) and `archive-dynamic-locator-admission` stage (449 files), original stable Rust reference pinned 2607c4629fe3eddad4e957247c6955358fc96e04, original public Custom450 gzip SHA256 b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970. Blood 0.0.22, compatible LLVM/clang19, grpcio 1.71.0 and protobuf 5.29.5, official protoc 3.21.12. Exact existing public prior source hashes and full stage ledgers are checked; fresh isolated directories only. Use separate compiler databases, and do not reuse a running database.

```sh
python3 "$PKG/stage.py" --repo "$REPO" --admission-stage "$ADMISSION_STAGE" \
  --admission-package "$ADMISSION_PKG" --out "$WORK/joint-stage"
python3 "$PKG/stage_readers.py" --repo "$REPO" --locator-stage "$LOCATOR_STAGE" \
  --joint-stage "$WORK/joint-stage" --out "$WORK/readers"
(cd "$WORK/joint-stage" && blood --db "$WORK/db-joint" check dynamic-receiver && \
 blood --db "$WORK/db-joint" lint dynamic-receiver && \
 blood --db "$WORK/db-joint" test dynamic-receiver -k 'scope6 selected' --engine vm --timeout 180 && \
 blood --db "$WORK/db-joint" test dynamic-receiver -k 'scope6 selected' --engine native --release --timeout 180 && \
 blood --db "$WORK/db-joint" build kaspa.archive_dynamic.main --release -o "$WORK/joint-exe")
for role in candidate cold; do
 (cd "$WORK/readers/$role" && blood --db "$WORK/db-$role" check dynamic-receiver && \
  blood --db "$WORK/db-$role" build kaspa.archive_dynamic.main --release -o "$WORK/$role-exe")
done
OUTER_NETNS="$(readlink /proc/self/ns/net)" unshare --user --map-root-user --net --pid --fork --kill-child=KILL \
  python3 "$PKG/verify_live.py" --admission-package "$ADMISSION_PKG" \
  --candidate-binary "$WORK/candidate-exe" --cold-binary "$WORK/cold-exe" \
  --repo "$REPO" --upstream "$UPSTREAM" --binary "$WORK/joint-exe" \
  --run-root "$WORK/live" --grpc-site "$GRPC_SITE" --protoc "$PROTOC"
```

`STAGED-SHA256.txt`: exact 455 writer-stage files; `CANDIDATE-STAGED-SHA256.txt`: 429 files; `COLD-STAGED-SHA256.txt`: 456 files. Existing candidate and cold source files match previous original frozen stage byte-for-byte. Output `joint-receipt.json` contains the independently verified physical state hashes, process case receipts and measured cold query summaries; separate source stage and binary digests are measured rather than asserted identical across builds.

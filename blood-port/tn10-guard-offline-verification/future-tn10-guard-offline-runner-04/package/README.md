# Exact tiny offline guard stage and capped deterministic runner

This package freezes a **34-source, 130,655-byte** in-memory stage map (ledger `022c6e3ab164c5581ebba4ecec6ba4c27860e485ae85ea64394f91ffb6e15f3f`). Prior pure guard manifest and source fixtures unchanged. The proposed stage contains 26 Blood test groups: 14 from the previous frozen source plus 12 additional hard-boundary groups. No Blood compile/runtime was performed to create the map. Stage default verifies in memory, never allocates a source stage. Only a serially authorized future offline test can run the capped launcher; no external peer or network access is authorized by this source.

## Exact source-only changes

The old 14-file package remains untouched and its exact manifest is verified. This overlay applies five exact private state hardenings: no final locator/optional final omission/close without structural proof Done, and no range-cap subtraction underflow on inconsistent internal counts. The proof parser and exact locator, immutable-header PoW and target source slices remain unchanged. `proof_fixture_data.blood` is just a renamed private copy of prior genuine public header re-encoding, not new capture or proof. Three public source headers' old canonical hashes and prior fixed-target receipts remain as before, with synthetic locator/ranges and no network/predecessor proof.

Additional unit test source (UNRUN until actual future report):
- exact raw 2MiB and aggregate 64MiB operation boundary arithmetic; native oversized raw envelope rejection before parser,
- canonical compressed RLE 262142-byte nearest upper below nested256KiB and one reference over; nested raw over cap; exact1024/1025 chunk count; 80x262142 canonical per-chunk upper sum and one additional minimal header exceeding20MiB,
- current v2 tampered version rejection; inconsistent private close/final stages cannot yield review,
- proof cap arithmetic using **synthetic injected near-cap counters** (exact 8192 chunks,65536 refs,64MiB raw/canonical and each over/refusal), unique4096 boundary using invalid injected dummy placeholders, duplicates/order, exact first/subsequent120s wait. These are one-shot unit controls, not actual 8192 chunks, 4096 genuine headers, 64MiB network traffic or an accepted proof. No source fixture fabricates a successful same-session full current proof.
- Source test groups reach only structural proof-read or refusal; production external approved socket/handshake token, actual close witness, original current pruning proof validation and all admission authority absent.

The 34-source map has 8 workspace members: guard, six exact existing pure dependency packages, and one tiny privacy probe. Old dependency tests omitted; all direct/transitive dependency descriptors have no caps, actual compiler resolution still unverified before execution. Private move probe baseline is empty namespace. Frozen `PROBE-MATRIX.json` includes external public positive resolution, private type/constructor/accessor negatives, namespace impersonation negative, internal one-move positive and moved-token reuse negative. Negative requires relevant diagnostic **and symbol**, not just any nonzero. A compiler unexpected success or ambiguity is an explicit fail/stop; no live capability claim.

## Static check without stage

```sh
PYTHONDONTWRITEBYTECODE=1 python prepare_stage.py HYDRATED_PORT PRIOR_GUARD_PACKAGE
```

Source plan validates prior frozen manifest/receipt, exact source hashes, exact overlay transformations and inherited fixture. `STAGE-PLAN.json` freezes each source origin, byte count, and hash. Python source parsed successfully; shell syntax checked. No compilers or live process started for these static checks.

## Future actual isolated run, one compiler at a time

Only after root explicitly authorizes serial execution, using a **fresh empty** tmpfs mountpoint. Previous actual storage launcher established this exact user/mount/net/PID isolation and readonly mount pattern. Here private tmpfs is kernel hard256MiB, stop at220MiB, parent tmp free>2.6GiB, host memory available>4.2GiB, shared disk>=1.15GiB. Actual runner verifies tmpfs total, fresh emptiness, source/workspace/shared and parent /tmp readonly, different network namespace and lo-only interfaces. No fallback to disk or unisolated compiler. Time max600 by example (up to explicit900 maximum), stop at first failure. Strict pinned Blood 0.0.22 executable SHA `00ef5d447d5caaf6ee633e00cf645aeb4904c7fd9f0e381145721d99067bfc88`; clang 19 binary SHA `0a3c55936ac43954fbe4914e6e73b577ca9e35e75d89ef13d3e28c187f41ca1a`. Host standard store read-only, no cache copying, no fetching, new cache entirely under tmpfs. Runner records only actual results and source ledger, exact logs hashes/tails and partial results, prints them to outer caller before private namespace teardown. Outer caller should retain stdout log separately (no copy of compiler/cache or prior assets). No deleting old source/evidence.

```sh
W="$PWD"
CAP="$(mktemp -d /tmp/tn10-guard-XXXXXX)"
OUTER="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --mount --net --pid --fork --kill-child=KILL \
 sh "$W/future-tn10-guard-offline-runner-04/package/launch_once.sh" "$W" "$CAP" "$OUTER" all 600
```

The runner checks exact version/pins -> one source type check -> one lint -> private interface probe checks (only two fresh probe source paths changed and restored) -> 12 exact filtered small VM groups (picked/executed/passed each1) -> 26 native tests together with exact expected test count. `phase=check` stops after type/lint/probes. No independent duplicate stage/cache. On any failure stop before later tests and report unrun; no automatic build/retry/hard cap widening. Native test binary/compile result is retained in temporary stage only until namespace process exits; outer stdout report preserves tested result and pins, not a persistent shipped binary.

An observed passing local pure suite would verify only offline proposal logic and exact fixture regressions. Still no live capture, original full proof validation, current predecessor authority, adoption, ordinary admission, status, DB changes or synchronization.

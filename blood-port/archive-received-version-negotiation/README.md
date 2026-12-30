# BK-IVY-RECONCILE-003: native received-Version negotiation

**Scope:** opt-in isolated historical archive transport. One existing Blood-native, source-qualified provider, two separately launched and bounded native reader sessions, same underlying proof, UTXO, locator, ordinary header/body and archive state implementation. No new canonical validator or storage owner. This is not live sync or public peer support.

**Current source:** Blood-Kaspa main `bda343b8aff0240ca8945ed540eaceb6bd1d2868`, tree `11b76408e4270ee4932ac0f50c3d2cb58a2f377b`, ARCHITECT blob `b3d1ae4e2db0e6d61024f19521356046ccfa23e5`; Rusty Kaspa v2.3.0 `2607c4629fe3eddad4e957247c6955358fc96e04`. Merged PR119 (`39889caa8209d1fad66a009d25af00594694675d`) is the exact base stage. This is a newly tested reconstruction, not recovery of an earlier lost unpublished package.

## What changed

Only three unique production-stage Blood source paths differ, recorded in [SOURCE-DELTA.json](SOURCE-DELTA.json). The new package adds two narrowly scoped patches without replacing existing tracked canonical sources:

- `on-demand-wire/wire.blood`: select version 10 or 11 from the actual received Version packet. Exact finite synthetic IDs 17 and 18, dedicated lab identity and network, agent/role, services/address/subnet and relay checks remain scoped. Reject a repeated Version before any archive output.
- `smt-live-client/peer_service.blood`: keep one existing listener, bounded nonblocking two-session poll and per-reader state. Remove arrival-index protocol selection and injected response corruption. Same original proof/state checks, archive service, requests, caps, route and response bytes.
- `dynamic-receiver/entry.blood`: select one of two finite lab reader identities with the original native validation path. A fourth **test-only** file `negative_entry.blood` exercises actual invalid handshakes. Neither path adds a validator, wallet, public peer or new authority.

The full accepted ordinary/generic/Antipast boundary is preserved: no expansion of the respective 1025 ordinary, 1024 generic/Antipast, or 4096 cumulative guard. This lab retains its original smaller 24-header chunk and 128 cumulative limit. The full 1025/4096 tests were not repeated here. No cryptographic reader identity, malicious whole-machine rollback protection, or changing-sink reset was proven.

## Actual verification

Fresh source recovery: exact 385 provider and 390 requester paths, all 39 pinned dependency blobs matched, original inputs unchanged. New candidate: exactly 385/390 production-stage files with three unique changed paths, plus one QA-only reader (391 files). An exact 15-file pure component was recreated. The included stage helper reproduced all three candidate manifests and the original independent source audit.

- Blood 0.0.22, LLVM/Clang 19.1.7, original protoc 3.13.0. Pure check passed; 8/8 VM and 8/8 native component tests. The earlier receipt is included because the wire and test files are byte-identical, not because its earlier provider source is the final provider.
- Final full provider/requester/QA checks passed, requester 1/1 VM and 1/1 native, four actual release binaries built. One provider lint advisory, three inherited requester graph advisories, and one LLVM loop-unroll advisory are retained honestly. No compile failure on final source.
- Recovered the original 22,321,689-byte published historical source receipt, all eleven exact input hashes/sizes and 321 original canonical header IDs. No raw input, generated state or wire capture was included.
- One isolated Linux network/PID namespace, **13 actual connections**: six full reads and seven pre-archive refused handshakes, each producing zero archival output. The first harness run completed the per-case observations but hit an over-escaped regex in its aggregate assertion; corrected harness only, same binaries, fresh second isolated run exited zero.
- Both protocol versions, reconnects after refusal, and two genuinely overlapping distinct readers were exercised. Actual order interleaved invalid peers and reversed v11 then v10 on identity17, reconnected identity18 v10 then v11, and overlapped identity17 v11 with identity18 v10. Duplicate Version was 10→11 before READY. Not the original proposed test order.
- Each successful reader received and validated its original 146 archive application frames: 26 requests, 120 responses, 112 ordered archived headers in 24/24/24/24/16 chunks, five ACKs, Done, 4 local echoes, and 108 bodies /216 transactions. Six positives = **876** exact application frames. The existing producer provided 459 original historical events.
- Independent audit checked both native endpoints' actual frame digests, distinct binaries and pre/post state, exact manifests, actual READY/CLOSED overlap, refusal terminals, and all 43 physical retained proof/state files. Separate digest-only audit checked every public projection. These are audits of the same run, not more socket cases.

Evidence: [NATIVE-BUILD-VERIFICATION.json](NATIVE-BUILD-VERIFICATION.json), [FIXTURE-RECOVERY.json](FIXTURE-RECOVERY.json), [ACTUAL-DIGEST-ONLY.json](ACTUAL-DIGEST-ONLY.json), [ACTUAL-INDEPENDENT-AUDIT.json](ACTUAL-INDEPENDENT-AUDIT.json), [DIGEST-ONLY-AUDIT.json](DIGEST-ONLY-AUDIT.json). The independent [EXPECTED-REFERENCE.md](EXPECTED-REFERENCE.md) and compare_receipt.py document the earlier, stricter proposed order/schema. **That proposed comparator was not executed to PASS against the different actual order.** No synthetic CLOSED marker for refusal, no invented normalized receipt. The executed independent comparator is audit_actual.py and the sanitized projection verifier is audit_digest_only.py.

## Reproduce in a disposable local environment

Use the two exact public Git revisions in [SOURCE-RECOVERY.md](SOURCE-RECOVERY.md). Use a reviewed, pinned Blood 0.0.22 toolchain, Clang19 and protoc3.13.0. Set `PKG` to this source package's absolute path, `BLOOD` and `RUST` to the two checked-out revisions, and `WORK` to an existing empty disposable working directory. Do not use a node's real data folder.

```sh
python3 -B "$PKG/restore_source_stages.py" --blood "$BLOOD" --rust "$RUST" --out "$WORK/recovered"
python3 -B "$PKG/stage_candidate.py" --recovered "$WORK/recovered" --out "$WORK/native"
```

The helpers perform source verification only; they stage the exact prior public packages then verify all three expected patched candidate manifests, recreate the minimal component and rerun the independent source checker. No network/compile/runtime action. For the verified component tests:

```sh
cd "$WORK/native/component"
blood --db "$WORK/component-db" check --all-errors --no-color
blood --db "$WORK/component-db" test --engine vm --all-errors --no-color
blood --db "$WORK/component-db" test --engine native --all-errors --no-color
```

The full candidate uses **separate** compiler cache/output locations:

```sh
mkdir "$WORK/native/bin"
cd "$WORK/native/peer"
blood --db "$WORK/peer-db" check smt-live-client
blood --db "$WORK/peer-db" build kaspa.archive_smt_full_server.main --release -o "$WORK/native/bin/producer"
blood --db "$WORK/peer-db" build kaspa.archive_live_smt_client.main --release -o "$WORK/native/bin/server"
cd "$WORK/native/receiver"
blood --db "$WORK/receiver-db" check dynamic-receiver
blood --db "$WORK/receiver-db" test dynamic-receiver --engine vm
blood --db "$WORK/receiver-db" test dynamic-receiver --engine native --release
blood --db "$WORK/receiver-db" build kaspa.archive_dynamic.main --release -o "$WORK/native/bin/requester"
cd "$WORK/native/qa"
blood --db "$WORK/qa-db" check dynamic-receiver
blood --db "$WORK/qa-db" build kaspa.archive_dynamic_negative.main --release -o "$WORK/native/bin/negative"
```

Any rerun should independently record its actual executable hashes/sizes; do not reuse these historical executable hashes as newly generated evidence. The five candidate sources and artifacts are verified by exact ledgers. Lint results and compiler advice may be compared against the recorded build.

Use a **separate disposable** hydrated source tree (from the recovery helper, copied before materialization) and the exact accepted PR119 recipe in `blood-port/archive-ordinary-native-peer/README.md`. The original public materializer, historical fixture generators and source-derived oracle are reused, not copied into this review package:

```sh
FULL="$WORK/recovered/hydrated"
# Take a disposable copy of FULL; use the copy in the commands below.
python3 -B "$FULL/blood-port/historical-transaction-replay-later/materialize.py"
python3 -B "$FULL/blood-port/archive-live-smt-ibd-state-loopback/generate.py" --emit "$WORK/inputs"
python3 -B "$FULL/blood-port/archive-live-dynamic-receiver/generate.py" --emit "$WORK/plans"
```

Verify the public restored source receipt SHA-256 `4e9fe9cb463c31e93ad651c150f523a7cdb58bc8c0aab03aa3165b121b6a2bec`, and exact generated inputs against FIXTURE-RECOVERY.json before a run. The original derive_reference.py can regenerate the independent public-reference digests from that same pinned Rust code and protoc; remove raw wire_hex fields before publishing any projection. Never use fabricated replacements.

Execute actual integrated tests only in a fresh isolated Linux user/network/PID namespace with no external route:

```sh
mkdir "$WORK/run"
outer=$(readlink /proc/self/ns/net)
unshare --user --map-root-user --net --pid --fork --kill-child=KILL \
 python3 -B "$PKG/verify_received_negotiation.py" \
 --fixture-source "$FULL" --negative "$WORK/native/bin/negative" \
 --outer-namespace "$outer" --producer "$WORK/native/bin/producer" \
 --server "$WORK/native/bin/server" --requester "$WORK/native/bin/requester" \
 --inputs "$WORK/inputs" --plans "$WORK/plans" --run-root "$WORK/run" \
 --receipt "$WORK/ACTUAL-RECEIVED-NEGOTIATION.json" \
 --capture "$WORK/ACTUAL-RAW-LOCAL.json"
```

The audit scripts are local-only. For exact reproduction, use the recorded candidate manifests from this package (lowercase names peer-candidate.json, receiver-candidate.json, qa-candidate.json) and a fresh NATIVE-BUILD-VERIFICATION.json with **the observed hashes and sizes from that run** at the native root. If toolchain changes produce different binary bytes, record that explicitly. The audit_actual.py checker accepts the private output directory, actual run tree, native build root, source delta JSON, and the pinned public digest reference. It produces only a sanitized aggregate. The supplementary audit_digest_only.py checks the projected digest-only receipt against the actual private captures and original reference. Retain the raw capture and generated state locally, never in a PR or report.

This is source-only archived skip-PoW evidence, not current network authority, real client identity, real funds, public peering, full stable IBD, or live Testnet10 sync. No completion score increase is claimed. Architect independent review and merge remain separate.

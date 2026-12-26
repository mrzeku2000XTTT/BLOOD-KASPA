# Post-virtual pruning signal, point advancement and recovery prerequisites

Pinned Rusty Kaspa v2.3.0 (2607c4629fe3eddad4e957247c6955358fc96e04) and Blood0.0.22. Actual complete original Custom450 historical skip-PoW archive (3,056 exact canonical header identities, selected-parent/GHOSTDAG/score/sample context). This is a source-only deterministic diagnostic and typed prerequisite, not observed historical runtime state, not current approval, no physical pruning/UTXO writes, public peers, mining, signing, keys or funds.

## Exact original compiled reference

The original pruning processor's **worker**, recover_pruning_workflows_if_needed, advance_pruning_point_if_possible, advance_pruning_utxoset, advance_retention_period_root, get_sink_timestamp/get_sink and confirm_pruning_depth_below_virtual are extracted verbatim from the pinned Rust files and executed. The original pruning manager's expected/current/next point machinery is compiled from the prior contextual Rust reference, using the same exact actual canonical source context. The original virtual processor's two-line drain-and-send pruning notification is executed on a deterministic modeled queue. No channel concurrency or original full resolve_virtual is claimed.

The std-only adapters deliberately model a receiver, locks, selected-chain traversal and in-memory marker stores. They assert the original WriteBatch shapes: one or more history rows + point/index (+ optional retention root), or exactly one selected-chain diff identity and its new UTXO position together. They require the requested diff row's actual original selected parent to equal the previously committed position. The actual UTXO diff bytes, MuHash recomputation, real DB/cache/concurrency and physical deletion are **not** executed here. The pruning callback records its invocation and models retention checkpoint completion on nonarchival configuration; in archival mode it records the callback but does not delete. The sanity callback checks only the terminal position identity, not a cryptographic UTXO root. Prior separately verified source-specific actual virtual/UTXO anchors remain independently pinned; this test does not manufacture full intermediate state authority.

An independent Python oracle reconstructs all 3,056 sample calculations and selected paths from the original source receipt, computes retention timestamps with the same documented floating-point config conversion (ceil to integer milliseconds), and compares **every** event to the compiled-original output. In total **19 scenarios, 6,138 events, 2,987 modeled selected-diff/position atomic batches, 21 point-metadata changes and 25 prune callbacks**. Two independent compilations produced identical output SHA256 3afb91e8ad3a2a905537bfa18baec30a493db3449e5bb691d59b42354255c8d0. All inputs use authentic original archive row identities; stop/IBD flags, initial markers and virtual singleton scenarios are explicitly modeled. The queue drain is checked for actual source notifications 656,657,855,1052 and never grows beyond the latest message.

| Actual archived sink / modeled notification scenario | Observed original marker result in model |
|---|---|
| 656 then 657 | first advances 0→206, 67 selected-chain diff identities |
| latest only 1052 | appends 206,402,602 in one metadata batch, 202 selected-chain diffs |
| archival notifications657,855,1052 | point602, but retention root/checkpoint remain0 |
| retention0.005 days and successive to1452 | point1003, retention root/checkpoint802 |
| very long retention, saturating timestamp subtraction | point1003, retention root/checkpoint0 |
| interrupted after2 diffs | point206, position6, retention root206, checkpoint0, no prune |
| fresh worker from position6 | resumes next 65 exact selected links, position206, checkpoint206 |
| startup IBD insufficient virtual depth or transitional flag | recovery waits; later actual sink with enough depth and stable flag resumes |
| transitional flag after original worker recovered | metadata ahead206, position0/checkpoint0; no diff or prune |
| stale long-gap latest3055 | appends 13 successive actual points to2604, 853 selected links, retention2200 |

Original metadata may be ahead of UTXO position and retention checkpoint by design. Original worker tries recovery only until its first successful startup recovery; during movement the exit/transitional checks can halt updates **after** metadata changes. This makes an explicit pending recovery marker essential. It is not valid to deduce that a pruning-point header alone proves its UTXO set is ready, nor that a prune callback proves deletion physically finished.

## Blood-native immutable prerequisites

kaspa.scalable_proof.open_pruning_workflow reopens prior pinned complete original canonical archive source, redoes its sealed depth/GHOSTDAG/sample validation, and rereads actual timestamps from the same source-validated header preimages. WorkflowStart carries an explicitly modeled initial marker roster, not a persisted local state. It is checked for exact ordered sample lineage, selected-path UTXO position, retention root/checkpoint members, and monotonic retention root relationship. audit_workflow computes exact event trace digest, counts and final markers; explicit missing predecessor/invalid layouts are refused. Its stricter safety control refuses moving again from an unfinished same-worker point if position != point rather than pretending the prior selected UTXO diff-state is present. It never mints runtime status.

plan_pruning_move is a sealed **read-only** proposed transition. It requires completed prior modeled point position and retention checkpoint, exact actual sink ID and enough singleton virtual depth, and derives the ordered new point samples, selected diff identities, retention root and exact identities. current_pruning_move unconditionally refuses. Real adoption would separately require authentic consensus state, exact rooted diff bytes, physical marker transaction and crash/restart proof. Arbitrary source IDs, incomplete old marker or selected-chain/sampling mismatch refuse.

virtual_notification.blood composes the previously verified actual opaque VirtualCandidate + CommitPlan from virtual-atomic-chain-commit-differential. It calls review_commit on the exact old virtual candidate, binds the returned canonical sink ID, source row and blue score to the independently rechecked pruning graph, preserves root and sequence, and replaces the previous pending signal **only** when that signal matches the exact previously checked candidate. Reorgs can decrease score; latest is commit continuity, not highest blue score. The actual original branch 656→657 (common651, reverse656 then forward655/657) supplies a native positive. Reverse657→656 produces a pending latest modeled signal with no new point; reapplying the exact 656→657 plan replaces it, derives point206 +67 selected rows, and refuses stale previous signal or stale old candidate. The prior commit plan is read-only and the signal is deliberately **prospective**, not an observation of physical commit success or an actual message sent to a running pruning worker. No real notification, current admission, or authority field is true.

Native Blood **3/3** (pure control, all 19 actual source workflow traces and input refusal controls, actual typed virtual-to-pruning link); VM **1/1**; check/lint0; **4 external compile denials** for private workflow timestamp/source, move roster, signal root and internal layout helper. Native stage uses exact prior source with identical copies of header/work deduplicated and explicit package dependencies, no original source edits. SOURCE-SHA256.txt contains final source/test manifests and receipts.

## Reproduce

Use pinned rustc1.85.1 with LLVM19 and Blood0.0.22/Clang19 from the earlier verified toolchains. The prior archive-utxo-relative-anchor fixture generator writes the actual independent anchors in scratch; provide that fixture directory to the native/combined privacy mode. No opaque data or executable is committed.

    python3 run_reference.py --check --stage /tmp/pruning-reference --rustc /path/to/rustc
    BLOOD=/path/to/blood python3 run_blood.py --engine native --anchors /path/to/regenerated/anchors
    BLOOD=/path/to/blood python3 run_blood.py --engine vm
    BLOOD=/path/to/blood python3 run_blood.py --engine privacy --anchors /path/to/regenerated/anchors

Primary source:
- [Pruning processor](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/pruning_processor/processor.rs)
- [Virtual processor](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/virtual_processor/processor.rs)
- [Pruning manager](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/pruning.rs)

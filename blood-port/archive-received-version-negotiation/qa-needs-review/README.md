# PR138: versioned QA driver unused-needs and observed lint correction

Architect review: original PR138 corrected head afa32f7bef7cfb9c931c9568738e3c2eb2af621b, comment 8139343802. New additive files in this review directory only; preserve all original 31 received-version files and nine copy-derive-review files byte-for-byte.

V1 removed only the unused std.sys.Process need from the negative driver run function (SHA256 cfdbeca8e3cf2b6d9ca7faa3a909f2f026396414cbc00195ca8a9f56fe583850). Its actual complete checker passed, and actual unfiltered full-package lint exited 1: it found two pre-existing silent_catch warnings (negative driver run and main) plus the three known requester graph manual_for_else advices. V1 is explicitly incomplete; its actual failed receipts and full diagnostics are retained here, not relabeled.

V2 fixes just the two observed additional warnings using fixed, no-data failure messages through the already-needed or Host-provided Stdio context. Original false/1 failure returns remain unchanged, and main remains Env-only. No new capability, lint suppression, payload, handshake/identity rule, transport setting or archive request. No other source changes. Corrected negative driver SHA256 3d58e7e316e52b39fa6fb88dcfd73ffbb7d93e5f02cf18822fd9cf4b44e5c01e. All 390 other QA-stage files and its package manifest are byte-identical.

Actual fresh V2 complete named-package check and lint both exited 0. The unfiltered 700-byte lint log is exactly identical to the prior three inherited graph advices; no warnings remain in this QA scope. See V1/V2-QA-CHECK-LINT.json and the complete matching raw QA-CHECK.txt and QA-LINT.txt. The independent read-only audit projection verifies the exact actual source ledgers, diagnostic bytes and receipt hashes.

## Reproduce the exact fresh QA source and diagnostics

First recreate the original PR138 corrected provider/receiver/QA sources by the original copy-derive-review/stage_copy_fix.py. Leave all original files and their receipts untouched. Use these new files to create a new disposable QA stage:

    python3 -B qa-needs-review/stage_qa_review.py --baseline-qa /absolute/original/native/qa --original-package /absolute/archive-received-version-negotiation --out /absolute/fresh/qa-review

The helper pins the prior source ledger, performs only the exact versioned negative source correction in the new directory, verifies all 391 source entries against the new ledger, and rechecks the original directory's exact bytes. It performs no runtime or network work. From the resulting QA source directory, use the pinned Blood 0.0.22 compiler in a separate fresh compiler DB and preserve both stdout/stderr and exit status, without filtering or suppressing diagnostics:

    blood --db /absolute/fresh/qa-review-db check dynamic-receiver --all-errors --no-color
    blood --db /absolute/fresh/qa-review-db lint dynamic-receiver --no-color

Scope of these new receipts is actual checker and lint only, no new release build or socket cases for this QA-only review. The separate stacked PR143 work has its own fresh changed-provider/QA runtime verification underway. Prior 13-case BK003 and both BK004 historical run receipts remain untouched; no claim that those are fresh corrected negative executions. This remains the finite restricted historical v10/v11 read-only lab, protocol 12 refused, no general Kaspa handshake, live/current authority, public network, funds or score increase. No self-merge.

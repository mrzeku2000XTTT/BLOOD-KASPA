# BK005 versioned driver ownership/cleanup correction (source only)

This is a proposed additive review correction against PR #150 exact prior head 627d6500ad3d651e0ddcd81fb4214ac8a193442d and current shared main review context 12ebaa227fa748b1707a8ee31d8bc90e9ebab33c, for ARCHITECT:REVIEW comment 8141183178. The old 27-file review, dependency PR #143, source fixture contract, helper, both execution-disabled gates, expected archive evidence, and all caps remain unchanged. Nothing in this directory executes a fixture.

## Exact ownership correction

The old launcher could successfully construct a subprocess and then fail a uniqueness assertion or output-file context close before registering the child. The corrected launcher pre-reserves a case record containing a null process in its owned ledger before creating a child. The returned Popen object is assigned directly to that already-present record within the output-file context. This is the first post-construction ownership operation, before file-context exit and any uniqueness assertion. The two identity checks remain fail-closed; the owned-record check excludes only the current record and records with no successful process construction. Distinct Popen handles are not deduplicated by numeric PID, and previous producer/provider processes remain separately owned by the original outer harness.

The final drain now independently attempts each non-null owned child's original bounded stop and verifies that a successful stop left no running child. A stop or its postcondition failure is collected and cannot skip subsequent owned child stops. The final original isolation check is separately attempted even after stop failures. No arbitrary PID/name kill, additional signal mechanism, resource stress, new runtime switch, or altered timeout is introduced.

The original case-matrix exception is retained explicitly. If cleanup succeeds, a bare raise propagates the original failure unchanged. If cleanup fails, the corrected driver fails closed with a BaseExceptionGroup containing all cleanup failures, with the original case-matrix failure first if one existed; cleanup errors override any pending successful return. Python 3.11+ is required for that exception-group facility (the source-only parser was Python 3.12). Actual local runtime failures and tracebacks, if observed in a separately authorized future run, remain local and are not published as raw output.

## Review files and next use

- driver-owned-child-cleanup.patch: three exact hunks against the frozen original driver source.
- verify_h2_setup_cases_cleanup_review_v2.py: complete corrected source, not a runnable entry. Both source-only execution guards still refuse.
- CLEANUP-CORRECTION-RECEIPT.json: prior Git/SHA pins, exact full-source and patch hashes, unchanged dependency pins, and static-only AST/replay results.

For a future independently authorized fixture staging task, the patch must apply only to the exact frozen driver bytes, or the full corrected source must be staged under the original driver filename adjacent to the byte-identical prior DRIVER-EXPECTED-CONTRACT.json and h2_local_probes.py. These unchanged dependencies are not duplicated or modified by the correction. The old source/main-reference pins and fixture expectations remain exactly as originally reviewed; the new main SHA is correction review metadata only. Do not activate either execution guard.

The in-memory exact diff replay and AST structural checks passed; **no driver import, subprocess launch, native compilation, socket, runtime cleanup test, or actual deadline-crossing test was performed**. No source-stage or runtime authority, production readiness, sync, or score increase is claimed. No publication or self-merge.

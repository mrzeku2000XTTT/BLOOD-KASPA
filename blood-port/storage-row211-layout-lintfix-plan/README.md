# Source-only correction after actual row211 lint refusal

The previous fresh 512MiB private capped attempt compiled a successful type check, then complete lint refused exactly two clone_in_loop findings. The actual receipt is frozen in storage-row211-layout-capped-result-10/package (manifest4b9e599e…); no native build was started. The full proposed 420 layout cases and 7,120 prefixes remain unrun.

This correction **does not apply any file to an old stage and runs no compiler now**. It recreates the exact previous 394-file source tree in memory, independently verifies the prior actual receipt and all source/evidence pins, and replaces exactly two expressions in complete/supplied_layout_read.blood, changing loop vector copies to read-only views:
- header choice on line110: c.left.view_of() / f.header.view_of()
- GD choice on line111: c.left.view_of() / f.ghost.view_of()

Both consumers take read-only [u8] slices. Borrowed vector field/branch syntax is used in the retained actual prior source (complete/cross211_driver.blood and pinned HTTP code); this corrected combination is **not yet typechecked or linted**. All other source bytes identical. No lint suppression, no changed fixture, expectation, result flags, archive context, PoW or admission policy.

PLAN.json and FINAL-STAGE-SHA256.txt freeze the exact revised source ledger, one changed file (two expressions), same 394 files and one expected 72,828-byte prior fixture. Reproduce in memory, no compiler/stage/fixture: python3 -B prepare_exact.py WORKSPACE. Output must byte-match PLAN.json.

The copied one-shot guarded runtime runner and launcher remain unrun; their cap and guards, original read-only evidence, strict PoW archived distinction, expected test coverage, and 03/04 modeled-layout status are unchanged. Fresh namespace and new cache only, no prior cache reuse or resumption. Explicit fresh serial authorization by architect required, and other compiler processes must be absent. One future invocation from workspace:

    W="$PWD"
    OUTER="$(readlink /proc/self/ns/net)"
    R="$(mktemp -d /tmp/row211-layout-XXXXXXXX)"
    unshare --user --map-root-user --mount --net --pid --fork --kill-child=KILL \
      sh "$W/storage-row211-layout-lintfix-plan-11/package/launch_once.sh" "$W" "$R" "$OUTER"

Exactly one new fresh 512MiB hard-capped tmpfs; 480MiB soft cutoff, scratch/shared/tmp parent readonly, host disk reserve1.15GiB, host memory4.2GiB and parent /tmp reserve2.6GiB. Typecheck and two zero-finding lints, two old small VM regressions, then at most one native release and actual run_layouts.py (all expected 19 calls, four new reads, 420 layout case evaluations/7,120 prefix refusals, no physical/status/current authority). Stop at any failure, no automatic retry or deletion. No external network, database mutation or copy. All source, physical owner, archive and 43 saved proof/state byte pins remain intact. Successful output would only verify supplied archival layouts and source-modeled03/04, not actual original physical full values or sync.

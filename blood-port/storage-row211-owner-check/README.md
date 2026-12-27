# Row-211 physical owner corroboration and single-snapshot parent view proposal

Two separate results, deliberately not interchangeable.

## Executed: existing native physical owner

This independent checker reopens the retained historical compact-header store **read-only**. It uses an already-built Blood native coherent-store-view executable (SHA256 e6ae1f8bb2e691dc6d0259973d67b90a92cbf3c3f593a31e1734f7d721ad8934) with its exact 51 source pins, not a fresh compile. It checks the same binary as a separate prior build; it never uses canonical header bytes as full-header database records. It does **not** execute the sibling's new combined row-211 bridge.

- Revalidated 26 original Kaspa v2.3.0 storage/processor source pins, the 16-step regular header commit ordering, 49 prior Blood source pins against local exact PR #122 head 634c82cc1277fa77359e906b4393120a11f5eaab, and all 1,200 BlockHash identities in the independent historical archive.
- Decoded the physical WAL, including frame checksums, deltas, prior/successor checksums, and each full sorted snapshot; verified 19 frames, 20 generations, all 40 final physical rows, 17 original key-family counts. Scope is the private fixture owner, not a production original database.
- Verified 14 actual native CLI calls in a fresh isolated namespace: seven successful cold views (before/at row-211 first revision, latest revision, three historical parent IDs, separately row605); six exact full-header/GHOSTDAG KeyNotFound errors for row211; one stale historical-generation refusal. Both persisted files and the archive remained byte-identical after the run. All source checks and native responses independently reproduced twice.
- Row211 compact record appears at revision 2. Its exact 28 bytes match the independently parsed original header: DAA 206, timestamp 1231006703586, bits 505090863, blue score 207. Original canonical row211 declares parents 206,205,204 in that order. Their local compact/relations/status rows are absent in this fixture. Row605 has compact-header, compact-GHOSTDAG and parent/child relations, but is not row211 and cannot supply its missing rows.
- The ten flags represent logical prerequisites, not ten database columns: authenticated predecessor status; full header with level; full GHOSTDAG; physical non-DAA; physical depth; global reachability tree/intervals/children/FCS/root; HST owner/conditional update; same-generation compact+both relations/edges; valid complete staging history; one atomic ordinary header commit. HST need not change on every header. Changes are conditional in the original code. None of the last two are physical keys. Local same-row compact presence alone does not establish any of the missing categories.
- The processing point206 model and the fresh source-declared point0 have distinct depth results. The original captured320 staging report remains blocked (338 > 256 antipast). The source-only high657 model cannot supply missing actual history. No current-state status, physical commit, or write permit is created, and processed compact records must not be promoted.
- The 1,200-header binary and 3,056-context source have different container SHA256s. This is a *canonical same-row/field comparison*, not a claim that they share an activated storage generation. The source-only GD/depth join expected pin is rederived, but not emitted by the old native owner. New bridge verification remains separate.

Reproduce from the retained baseline artifacts:

    PYTHONDONTWRITEBYTECODE=1 unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 check_existing.py BRIDGE_PKG HEADER_COMMIT_AUDIT_PKG DEPTH_OVERLAY_PKG COHERENT_STORE_PKG COHERENT_NATIVE_REPRODUCE_COMPILE_ROOT EXISTING_REV19_STORE HEADER_ARCHIVE ORIGINAL_RUST_CHECKOUT SOURCE_BLOOD_PORT CHECKOUT_WITH_PR122_HEAD

The script produces VERIFY.json on stdout. The trusted inputs are prior ledger-pinned public archive and private fixture store, not newly acquired peer material. No new compiled binary, fresh Rust serializer, real authority, or production state storage.

## Proposed additive entry point; source transformation only

The existing owner currently checks the candidate in one coherent read, while each independent parent status query opens another one. The add-only source proposal adds `coherent_parent_view` and `coherent-parent-view` to the *same* native Blood read owner, without a second database or admitted state. Derive direct-parent IDs from the pin-checked candidate's canonical header under the single selected snapshot; derive compact metadata, both parent-store callbacks, both actual reverse-edge presences and status-key absence for each. Never accept parent IDs from the caller. Preserve source and WAL rechecks before releasing a result. The cap of 16 applies only to this small archive evidence view, not to Kaspa consensus. Report local physical observations only: differing scopes and even all local booleans true cannot prove consensus authority.

    python3 stage_proposal.py PREVIOUS_COHERENT_STAGE PREVIOUS_COHERENT_PACKAGE

Checks all 51 original source pins. Optional --overlay-out NEW writes two source files only. Current proposal expected output hashes in PROPOSED-PINS.json. The implementation and new CLI itself are not compiled or executed in this package. Previously executed native tests above use the old independent read-only entrypoint, not the proposed command.

Before adoption test: row211 revision1 missing, revision2/latest valid with 206/205/204 in source order and zero status/links; row605 across revisions before/after both relations and compact GD, two real reciprocal edges, no status; genesis empty roster; non-roster/unknown and stale revision/active pin refuse before output. Corrupt future WAL, wrong source pin, partial frame, extraneous configurable parent input and write verbs remain rejected. Compare same exact physical snapshot and original boundary data before and after. Do not alter public RPC, on-disk schema, current admission or privacy of underlying evidence.

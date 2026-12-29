# Ordinary isolated candidate + held normal local relay: exact source-map compatibility

**Metadata only; no source owner integration or runtime qualification.** Sibling proposal for draft PR 173. Immutable inputs: PR 173 commit f7d9614a3f958fc42475753cd46029c039d2a43f (corrected source64) and PR 175 commit 1be0787b808e5e37baf09ffbaf743918d65fbd24 (held relay source75 with source73 graph manifest). Main observed by architect: fc99e8ce32297969d88c8406c0670888122624a1. No existing canonical source or previous draft file changes. No compiler, target runs, fixture generation, current authority, public network or source materialization.

## Independent exact metadata composition

The common schema2 full-pure and full-native source62 path inventories have 491 and 499 rows. The candidate path inventory has 496/504 rows; the relay graph compatibility inventory has 496/504. The candidate changes nine paths (four replacements and five additions), the relay changes eight paths (three replacements and five additions, **counted relative to original source62, not relative to the separate normal-peer source66 intermediate**). The changed path sets are disjoint. Their union has 17 exact overlay references, seven replacements and ten additions. All six actual pinned public ledger files were read, their SHA256 and Git blob hashes independently recomputed, and each matched its published package manifest. Every one of the 17 referenced public overlay source bodies was independently SHA256- and Git-blob-checked against the new ledger row. No body is copied here.

- Full pure: 501 rows, SHA256 `52e1bd2779567cfccea32f139e111e2d63079563bee2cfe66b0415e9502ed2a6`, 484 unchanged common-base paths.
- Full native: 509 rows, SHA256 `32d0cdcbf39d5553c9bab232b4230e2760f3018729f78e0ac19d5783f13cb985`, 492 unchanged common-base paths.

These are prospective full-stage ledgers, not fresh stage inventories. They were constructed from existing public pin maps; no local private/scratch review receipt or stage bytes were assumed available. No focused test map is created; existing focused test scopes stay with their owners.

## Replay the static comparison

1. Use the immutable commit, repository path, Git blob SHA-1, and SHA-256 in `COMPOSITION.json` to identify all six original text ledgers. Validate each ledger against its source package manifest, including the nested source73 manifest pinned by the source75 outer package.
2. Parse each input as `64 lowercase hex + two ASCII spaces + POSIX-relative path + LF`. Reject malformed records, duplicates, absolute paths, traversal, and missing or unexpected rows. Derive independently the candidate and relay deltas against each mode's common base; require unchanged old paths byte-identical by digest. Require no deletions, exactly nine candidate and eight relay changed/added paths, and no overlap.
3. For every delta entry, check old digest or absence plus new digest against the exact immutable overlay reference listed in `COMPOSITION.json`. Hash the referenced public source bytes, verify the Git blob identity, and compare to the expected digest. In particular select **source73 stage-manifest/dual/package.blood**, not source71's graph-incompatible dual manifest. The former keeps the existing graph bundle-context dependency and adds only the existing capless relay dependency.
4. Apply both deltas to the same original base map, sort by POSIX-relative path as bytes, emit exactly one LF-terminated record per path, and compare every output byte and digest to the mode-specific new ledger and listed count. This proves the source hash maps do not conflict; it does not prove stage closure or a build.
5. Before any downstream qualification, independently review this sibling's exact package manifest and the original source boundaries. Materialization and execution of any actual stage require their own qualified environment and explicit acceptance evidence.

## Remaining consensus gate

The isolated candidate catalogue's cold schema2 handoff is read-only and local: opaque cold observation, `rebound=false`, GraphRunning fixed local source-derived grouped rows, and held structural/PoW inspection. It is not an original normal consensus graph/status owner. The held normal local relay is a private supplied-fixture queue, not a real peer-origin callback, original atomic job-channel, or current-context proof. Their source paths can coexist; neither yields the missing common original physical generation/status, task dispatch, accepted parent/DAA/selected chain context, or proof-backed admission. A real predecessor positive fixture and qualified original physical/reference execution remain unavailable. No synthetic status, current graph, or reusable acceptance permit is proposed here.

All existing runtime, private fixture, historical receipt and capability boundaries remain unchanged. Keep as source-only draft until applicable independent review and genuine qualified runtime tests are available.

# PR #2 audit: what should actually be kept

**Result:** mechanically mergeable, but recommend selectively porting narrow regression fixtures and tests into current main, not adding this branch's parallel, weaker storage/authority architecture wholesale. No merge or branch edits performed.

## Exact comparison and independently run tests

- [PR #2](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/2), "Prepare the post-26 nonzero archive append gate", open. Declared base [ivy/node-integration-tn14 @ 818eb964](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/818eb9649cc0dc71d8e9050e855743b766375039); head [grok/nonzero-append-gate @ 8c2ca6d7](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/8c2ca6d712974a541987237ba4afa6e0adda90aa); 44 commits ahead, 0 behind actual base; 40 paths, 7,833 additions, no deletions; 39 added files and one appended README. Latest observed [main @ b9300bfa](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/commit/b9300bfad8bf7349d4109ed9bf48ea3bff9afe91); diverged 85 ahead/14 behind (head versus main, compare main...head); merge base 643b5dde60fa1be99646623de931c64f0384379c. Git merge-tree dry-run passed with tree 0ef4581346851e3b2bde142c1077275cd362bccc, no branches changed. No exact-path collisions with main's edits, and none of PR2's 40 exact pathnames exists on main. That proves file-level mergeability, not independent feature need.

- The original PR body says only 14 gate cases, and Blood check/test/lint weren't run. That description is stale: later in the same head, the rule/objects/manifest/image verification reports show substantial native execution. I fetched this exact head and ran its exact four Blood packages independently with pinned Blood 0.0.22, native Linux Clang19, scratch-only environment and isolated network namespace. Four check and lint commands passed (zero findings); rule VM 22/22, native 22/22; objects VM 11/11, native 11/11; manifest native 15/15; image native 81/81. **129/129 native + 33/33 VM**, no failures/refusals in runs attempted. Did not attempt image/manifest VM (host filesystem cases require native and image's own recorded VM pass has 4 refusals). No node started, current network, signing, funds or live state publication. PR body and parity-register score 26 do not justify a numeric repo-wide parity score.

- Binary fixture `extension.bin` = 6,144 bytes, SHA256 `f3208999e0297d7aa1e32eea35634dfa60b2f5c60ad3faa389afcb2a90591d95` matches the branch-stated pin. Header/body extension represents public historical archive rows 691..695, not executable code. Pinned original public upstream archive SHA256 `b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970` independently checked. **Python gate, plan, and byte-oracle reruns all passed, with every receipt field exactly matching committed JSON** in a fresh isolated no-network process. Gate SHA256 94387a89fcf088f583ee01e170254b82d38823e7d5065df5345fe7f6d693e0f2; plan 14b0652f84697aee607e2150a36c26f87ad9888a07a63b53bc3da715e5fb686c; byte oracle 49361d145514ce8b82b452e37b59a1a2ce77e6188cf64050308a607659d0dea2. Independently regenerated extension bytes exactly reproduced the checked-in 6,144-byte binary, not just its digest. Used reviewed imported prior reference scripts and pinned existing root reconstruction; no upstream Rust recompile, node runtime, external peers, or current admission.

## Main already has stronger verified tools; where PR #2 adds something

I read the exact current main source, not just names. [Full typed evidence](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/b9300bfad8bf7349d4109ed9bf48ea3bff9afe91/blood-port/archive-full-type-state/evidence.blood) has opaque Evidence and Transition with private fields and derives selected-chain paths from actual full Proof, not caller booleans. `prove_transition` lines 143–159 validates real endpoint state, ordered selected ancestry, common ancestor, and explicitly denies live authority. [Full durable adapter](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/b9300bfad8bf7349d4109ed9bf48ea3bff9afe91/blood-port/archive-full-durable-storage/adapter.blood), lines 6–8, 31–81, seals FullWitness, FullActive, FullPlan, verifies actual typed rows and root, constructs 64-shard atomic plans, commits, reopens, and restores typed rows. [Indexed disk](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/b9300bfad8bf7349d4109ed9bf48ea3bff9afe91/blood-port/archive-indexed-persistent-state/disk.blood), lines 47–133, checks each shard digest/length, WAL replay, previous revision/before-image, exact expected rows and stale marker before publication, with immutable generation reopen. [Storage journal](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/b9300bfad8bf7349d4109ed9bf48ea3bff9afe91/blood-port/storage-journal/journal.blood) independently encodes/replays WAL batches; [UTXO codec](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/b9300bfad8bf7349d4109ed9bf48ea3bff9afe91/blood-port/utxo-persistence/codec.blood) validates/canonicalizes snapshots, revisions, removals and additions. [Chain index](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/b9300bfad8bf7349d4109ed9bf48ea3bff9afe91/blood-port/archive-persistent-chain-index/index.blood) already exposes forward/reverse lookup, selected-chain path and reorg computation. Main native durable verification documents 4456→4654→4853→5000→4853→4654→4456→5000, eight coherent generations/reversible reorg and exact row restore, all archived only.

The source-receipt SHA in main's `archive-continuous-pruning-full/checkpoints/manifest.json` matches exact previously materialized full replay receipt `c35890da9251bfd124fb30cf6ed1ba7f9045db09db949ca6319aad2d4968050e`. I independently read that main-pinned receipt:

| Source row | Selected parent | UTXO count | Root prefix | Sequence prefix |
|---|---:|---:|---|---|
| 688 | 686 | 1158 | 499d9e14 | 55e84c3e |
| 691 | 688 | 1164 | e43a9b9d | 3ad961c6 |
| 692 | 688 | 1164 | e43a9b9d | 3ad961c6 |
| 695 | 691 | 1172 | bc200127 | ca6d9bba |

So the actual underlying roots, selected parents, block IDs and sequence commitments are already covered by current main's complete native replay of 5,000 original source rows, including 4,680 actual accepted-state and sequence transitions. Yet main's retained durable points do **not** include 691,692,695. PR2 adds a useful **specific physical byte-regression fixture**, not otherwise-established new consensus capability: sibling→single selected-chain append, 3 exact forward/reverse/height operations, 4 removes/12 adds in seven changed shards (19,22,26,28,30,42,44) and 57 unchanged, actual row 691→695 generated object/manifest/redo bytes staged and reopened in temps. Preserve that coverage; use our existing sealed storage path for durable commit/restart, add explicit sibling→append test to it. Current main's state proof is also historical skip-PoW; neither branch proves current Testnet-10 synchronization.

Two production-blocking trust boundaries in PR2:
* rule.blood and objects.blood admission functions only compare caller-constructible public structs against known expected constants. They are good fixed regression assertions, not sealed proof issuers.
* image/stage.blood (lines 38–145) and manifest/stage.blood (lines 82–138) accept caller-selected paths, bytes and a self-supplied expected hash. Filename/hash check plus lstat and nofollow read-back ensures data integrity within a test, not proof-derived authorization of those bytes; there is a narrow substring denylist, no dedicated trusted root/opaque plan. Manifest staging doesn't invoke semantic manifest parser; `staged_manifest_view` checks only size/magic/hash, returns row/revision/previous. `publish_staged_append` and manifest publish deliberately refuse marker publication. `journal_open.blood` only handles zero or one frame; `open_journal` checks checksum/shape but does not itself apply validated logical removals/additions; separate `replay_image` does that. Do not make these production state authority. They are expressly scoped fixtures and tests, not deception.
 
## Every changed path (40/40)

All paths below are relative to `blood-port/`. "Keep test" means translate/incorporate exact assertions/vector data into the existing audited main harness, not blindly copy a second implementation. "Replace" means actual main functionality should be reused. Docs/fixtures are not runtime code. All four native Blood package entrypoints compiled and passed check/lint as above.

| Path | Classification | Need / recommended treatment |
|---|---|---|
| next-tn10-nonzero-append-bytes/README.md | documentation | Preserve concise source/byte oracle explanation in regression docs, not another production module. |
| next-tn10-nonzero-append-bytes/VERIFICATION.json | targeted receipt | Keep row-specific independent immutable byte/hash pins as test evidence. No runtime need. |
| next-tn10-nonzero-append-bytes/verify_bytes.py | independent test oracle | **Keep test.** Reconstruct exact maps, 7/57 shards, manifests and redo bytes from original archive; compare against current codec, not run during node startup. |
| next-tn10-nonzero-append-gate/README.md | documentation | Keep scope/refusal note only; old post-26 branch progress not main milestone. |
| next-tn10-nonzero-append-gate/VERIFICATION.json | targeted receipt | Keep assertions/pins and 14 cases if reproduced; no new authority. |
| next-tn10-nonzero-append-gate/verify_append_gate.py | test-only constant gate + oracle | **Keep test** mutations/specification and public source check; not production gate. Main actual sealed transition supersedes caller-dict equality. |
| next-tn10-nonzero-append-image/README.md | documentation | Keep exact append/stage behavior, limits, data-generation explanation. |
| next-tn10-nonzero-append-image/VERIFICATION.md | test receipt | Keep row-specific native 81-case evidence and explicit no-commit scope. |
| next-tn10-nonzero-append-image/fs_tests.blood | test-only | **Keep test** temp-dir roundtrip/reopened expected bytes; run through canonical main storage. |
| next-tn10-nonzero-append-image/generate.py | fixture generator | Keep test oracle for selected-chain forward/reverse map and image/WAL byte generation. Replace production codec duplicate. |
| next-tn10-nonzero-append-image/generate_manifests.py | fixture generator | Keep test generation of linked parent/child manifest bytes, avoid redundant generated implementation. |
| next-tn10-nonzero-append-image/generate_shards.py | fixture generator | Keep exact seven changed physical shard fixtures if needed. |
| next-tn10-nonzero-append-image/generate_unchanged.py | fixture generator | Keep 57 unchanged shard fixture oracle; compress/deduplicate generated data. |
| next-tn10-nonzero-append-image/image.blood | duplicate runtime-shaped code + tests | Extract forward/reverse selected-map append assertions and expected objects; main UTXO snapshot/WAL codecs should provide canonical byte implementation. |
| next-tn10-nonzero-append-image/journal_open.blood | limited duplicate parser/replay + tests | Replace with main production WAL; keep exact one-frame/zero-frame and malformed/replay tests. Not a full journal authority. |
| next-tn10-nonzero-append-image/manifests.blood | generated fixture data | Keep expected test bytes/digests only, preferably compact/generated. No new runtime. |
| next-tn10-nonzero-append-image/package.blood | package/test build manifest | Needed only if standalone regression retained; otherwise integrate tests under existing package. |
| next-tn10-nonzero-append-image/shards.blood | generated fixture data | Keep 7 changed shard expected row/bytes; compress or regenerate, no production algorithm. |
| next-tn10-nonzero-append-image/stage.blood | weaker FS API + test suite | Do not integrate caller-hash staging as production; keep actual nofollow/temp/replay/no-marker/refusal tests and compare canonical main sealed plan/commit. |
| next-tn10-nonzero-append-image/unchanged.blood | generated fixture data | Keep 57 reused shard expected rows/digests as test vector, not 282KB static runtime duplication. |
| next-tn10-nonzero-append-manifest/README.md | documentation | Consolidate manifest and stage semantics into existing storage docs. |
| next-tn10-nonzero-append-manifest/VERIFICATION.md | test receipt | Retain exact 15 native cases as historical fixture evidence. |
| next-tn10-nonzero-append-manifest/fs_tests.blood | test-only | Keep isolated manifest write/read/refusal regressions as needed in current disk harness. |
| next-tn10-nonzero-append-manifest/generate.py | separate fixture generator | Keep oracle deriving exact KBBIDX64 descriptor entries, not a parallel production manifest generator. Different file from image/generate.py. |
| next-tn10-nonzero-append-manifest/manifest.blood | duplicate manifest encoding + tests | Replace production KBBIDX64 codec with main index implementation; retain row-specific linked descriptor expected-byte tests. |
| next-tn10-nonzero-append-manifest/package.blood | package/test build manifest | Needed only isolated test package. |
| next-tn10-nonzero-append-manifest/stage.blood | weaker FS API | Replace with existing sealed main disk stage/commit; caller-supplied bytes/hash aren't authorization. Keep no-marker and malformed/hash tests only. |
| next-tn10-nonzero-append-objects/README.md | documentation | Preserve scope and pins; no runtime need. |
| next-tn10-nonzero-append-objects/VERIFICATION.md | test receipt | Keep 11 verified equality/rejection cases if consolidated. |
| next-tn10-nonzero-append-objects/objects.blood | fixed caller-data equality gate | Superseded as authority; keep expected lengths/pins and mutation cases as test-only oracle. |
| next-tn10-nonzero-append-objects/package.blood | package/test build manifest | Needed only isolated test package. |
| next-tn10-nonzero-append-plan/README.md | documentation | Keep exact distinction single 691→695 append vs old 692→695 reorg; no production scope. |
| next-tn10-nonzero-append-plan/VERIFICATION.json | targeted receipt | Keep exact selected-map append plan, shard counts and digest provenance as regression. |
| next-tn10-nonzero-append-plan/extension.bin | public archive fixture | Keep only if exact source reconstruction requires it; a verified 6,144-byte data fixture, not executable/new protocol. Main original public corpus already contains source rows. |
| next-tn10-nonzero-append-plan/verify_plan.py | independent test oracle | **Keep test** for exact three operations and refusal of incompatible seven-op own generation; integrate with canonical main selected chain and full-state storage. |
| next-tn10-nonzero-append-rule/README.md | documentation | Preserve narrow fixed rule and refusal scope in test docs. |
| next-tn10-nonzero-append-rule/VERIFICATION.md | test receipt | Keep 22 verified rule cases; no current authority proof. |
| next-tn10-nonzero-append-rule/package.blood | package/test build manifest | Needed only isolated test package. |
| next-tn10-nonzero-append-rule/rule.blood | fixed caller-data equality gate | Superseded as actual authorization; re-use its expected fixture/mutations on sealed transition/plan. |
| parity-register/README.md | branch-specific documentation | Do not transplant its 26/100 score into current main. Retain independent evidence if consolidated without unsupported parity score. |

## Work worth doing next

Add a targeted new regression to current main's already stronger sealed proof and native storage: retain rows 691 and 695 from real complete archive, obtain a real `Transition` and `FullWitness` for both, verify three selected map operations and four removes/twelve adds, and compare seven changed shard journal bytes and 57 reused digests directly against PR2 oracle. Actually commit/reopen in disposable data directory, verify old marker and all rows, reject stale sibling route and mutation, and keep archived-only. Do not infer a 26→27 score or claim current chain admission. If desired retain PR2 as an independent test-only branch until this selective port passes. No merge or write to repo done.

## Shared implementation follow-up

This review preserves the contribution and credits PR #2 (identified by the project owner as Grok Build's contribution). The full forward/reverse selected-chain physical map and contiguous index invariant are not yet part of main's atomic full-state generation. Build that generic map WAL and generation binding with the existing strict parser and sealed full proof. The 692→691→695 regression should validate old/current map identity, append index 234 and retain 691 at index 233, exact seven changed and 57 reused shard objects, and inverse/restart. The append-bytes README incorrectly says row 692 stays at index 233; the underlying verified code correctly requires row 691 and excludes 692 from the child map. No code in the contributor branch changed and no merge performed.

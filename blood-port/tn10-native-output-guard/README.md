# Offline-node operator output guard (source only)

Assignment BK-GROK-033, same-PR correction BK-GROK-033-R1. The source
review below is still the public offline-node delivery between prior
public `tn10-native-node`
`a0113bfdd21b09b9b10cf7eeb3fd1099760cd7ec` and main
`288ebb7982bd873176b5f245ab7a940e2a1a1009`.
Pinned reference remains rusty-kaspa 2.3.0
`2607c4629fe3eddad4e957247c6955358fc96e04`. It was not fetched again.

## What changed between those commits

`git diff --stat` of `blood-port/tn10-native-node` is empty.
`blood-port/tn10-native-node/test.sh` is the same blob at both commits,
SHA256 `01ca94b62e167dc34352ef6440650db455d37911f6b2f230888e148e436db142`.

The only direct source differences under the three named disk owners are
append-only. Each `VERIFICATION.md` gained a short note. Those notes were
not re-executed here.

| owner | prior disk SHA256 | current disk SHA256 |
| --- | --- | --- |
| `archive-indexed-persistent-state/disk.blood` | `07435717afd074dc1a0d80b0551142bf82b9952c4863899782fa16eb8a70f6e8` | `3a9974b639977a30863d433c01934f600f0084881aed866242aeda3d4704ff60` |
| `node-candidate-storage/disk.blood` | `d715a20593bece39365516fa36dee9fc98807732c600858408e49b42114bb974` | `2f8aa3ae6189c1b7617bc76c7d4dc16452b4a23d9d6f1a9e14855d6ce9af289f` |
| `tn10-sync-progress-store/disk.blood` | `235d140da7d4a39a69c5c088044c9e59aa83d483fe840085cea541deecc56cf7` | `c712c5444a2d9e2c63ea4e1389739d50802a704c4dd08868089b60ef260b09da` |

The assignment's public closure count of 186 direct and 30 nested sources
was not re-enumerated in this review. The diff above is the complete
direct difference for those three owners plus their verification notes.

## Existing owners are unchanged

No existing function body was modified. The notes below name the
unchanged init, status, query, EOF, and recover bodies.

`archive-indexed-persistent-state/disk.blood`

- `load` reads a manifest and shard objects and checks them against the
  witness. It does not write the active pointer.
- `reopen` still reads the active pointer and calls `load`.
- `activate` is the writer: `stage`, then `write_durable` of the pointer.
- Appended `reopen_generation` rejects a digest that is not 32 bytes or is
  all zeros, reads `manifest-<digest>`, checks `sha`, then calls `load`.
  It does not call `activate`.

`node-candidate-storage/disk.blood`

- `load` reads and returns `rebound:false`.
- `rebind` compares expected candidates in memory and sets `rebound` on a
  clone.
- `reopen` is still `audit` (active pointer) plus `rebind`.
- `activate` still stages and `write_durable`s the pointer.
- Appended `reopen_generation` uses the same digest read, then `load` and
  `rebind`. It does not call `activate`.
- `generation_previous` returns `v.manifest.previous.clone()`.

`tn10-sync-progress-store/disk.blood`

- `load_gen` reads `generation-<digest>` and replays the tape.
- `bind_catalog` still calls `kaspa.node_candidates.reopen` (the active
  pointer), not the new digest path.
- `reopen` still reads `active(prefix)` and then `bind_catalog`.
- `stage_intent`, `publish_candidates`, and `finish` remain the writers.
  `finish` writes the active pointer. `recover_pending` still calls
  `publish_candidates` and `finish` on its existing path.
- Appended `reopen_generation` calls `load_gen`, then
  `kaspa.node_candidates.reopen_generation` (the new read path), then
  checks `status` for catalog digest, `source_rebound`, staged evidence
  count, `!active_current_utxo`, and `admitted_current_blocks==0`.
  It does not call `publish_candidates`, `finish`, or `stage_intent`.
- `generation_previous` returns `r.manifest.previous.clone()`.

The appended functions cannot move either active pointer. No existing
function body was modified. Fresh runtime compatibility remains
unverified. That is not a proof of no semantic regression. The existing
CLI commands in `blood-port/tn10-native-node/README.md` stay as they are.

## The actual gap

`test.sh` ends the operator handoff with:

```sh
if [[ -n "${OUTPUT_BIN:-}" ]];then cp "$scratch/blood-tn10-node" "$OUTPUT_BIN";fi
```

That line has no absolute-path check, no absent-destination check, and no
symlink refusal. `cp` overwrites an existing destination. The line was
already present at `a0113bfd`. The three disk appends did not add it.

`blood-port/tn10-transaction-evidence/materialize.py` already refuses
symlink follow and overwrite for its own checkpoint and receipt paths.
That does not cover `OUTPUT_BIN`. This package does not edit
`materialize.py` or `test.sh`.

## This patch

`guard.py` `snapshot_absent_destination(operator_root, destination)` is
check-only. The operator root is an explicit argument. There is no
default root, environment root, or current directory. The snapshot is
returned only when all of these hold:

- both paths are absolute lexical POSIX paths below the filesystem root
- neither path contains an empty component, `.`, or `..`
- the destination is strictly inside the operator root by path
  components, not by a string prefix
- every ancestor from the first component through the parent exists,
  `lstat` says it is a directory, and it is not a symlink
- `lstat` of the destination raises `FileNotFoundError`

A returned snapshot is boolean false. `publication_permission`,
`held_directory_identity`, and `check_to_copy_race_closed` are false.
Success means only that this snapshot passed. It is not publication
permission. The precheck cannot close a check-to-copy race and is not
no-overwrite or no-symlink publication.

The function does not create, copy, replace, or export. `main` writes a
refusal and returns 2, so running the file does not launch a node and
does not call the check. `test.sh` does not call this module.
`HANDOFF.diff` is a note, not a patch, and must not be applied. It
requires a later held verified directory identity and an atomic
absent-only no-follow, no-replace publication. It does not authorize
check then cp.

No existing function body was modified. No fresh qualified build was
run. Fresh runtime compatibility remains unverified. That is not a
proof of no semantic regression. Tests for the existing node stay
UNRUN. Runtime stays HOLD. The `VERIFICATION.md` paragraphs that claim
earlier reruns are not results of this assignment.

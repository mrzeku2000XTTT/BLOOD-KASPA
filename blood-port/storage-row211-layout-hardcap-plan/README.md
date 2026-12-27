# Exact capped test plan for the integrated row211 read-only layout verifier

**Source-only preparation, no source stage/cache directory populated, no fixture binary generated and no compiler/VM/native run started.** The prior native cross verifier remains independently tested, but the new strict bincode and modeled03/04 integration is uncompiled/unrun. This package prepares a one-shot future isolated test only; it is not a DB writer or ordinary-header processor.

The previous sealed row211 verify-read owner already demonstrated strict fixed PoW fails the target before physical lookup; the same native cross owner separately observes archival compact-header rows at rev2/19 with ten real missing physical/authority prerequisites. The semantic 3056 historical and compact 1200-header source contexts have different pins; no common generation. The overlay compares supplied previous original-source bincode outputs against that same private record handle. The actual extracted original Rust serde/bincode serializer emitted the canonical header and four legal full GD byte orders, but is not the full original node/RocksDB. The 03 non-DAA and 04 depth values are source-derived modeled layout predictions, not executed original bincode. No physical full records or status exists. The strict read cannot enable either.

## What was actually verified during preparation

- Prior combined read-only native stage manifest SHA 9b697dccb95e4d2003bf57322102aa142cdacc89b74fb5e01f85edc3643de3b4, 391 exact files, plus exact previous five-file supplied-layout overlay (2 replacements/3 additions). All source and receipt manifest pins verified. Reconstructed bytes only in memory.
- Exact new stage: **394 files, 6,149,500 bytes**, expected ledger SHA **7f9baf1a1c812946c5de89a5f6c761f9580e1789f657d6b5b70694c5cb128f9f**. New ledger uses sorted string paths; prior manifest ordering independently hash-checked. No old stage edited. The new closure retains existing entrypoint and unchanged package/workspace manifests, no new dependency/caps.
- Existing source-only fixture oracle rerun from both exact prior original Rust serializer output files. Each reconstructed **72,828 bytes**, SHA **598c3c998e838412b3055c5a4fb419f670dd09c4f3946bd6e84a6f5b5e76cf17**, no materialization. 105 cases per read, plus 500+1,280 truncated-prefix refusals for the five unique original full values. Source oracle expectations, not runtime results.
- Exact existing six private input byte pins, both separately retained 43-file proof/state trees byte-identical, tree ledger SHA 55482fc1ca9818510c5ae37452f82fa355c2623f87b04b9f083f8a9b3d706a8e. Exact immutable compact fixture and distinct wrong late CRC fixture trees and physical archive SHA pinned. Original files not copied or written.
- Installed Blood compiler and clang19 executable hashes checked without executing. Source-only helper syntax parsed. No native tests now.

PLAN.json gives exact paths and all expected file/tree/hash/count values. False execution flags stay false until a separate actual receipt exists.

## Future one-shot test: scheduler authorization required

Use only after the architect confirms other builds have exited and free-space/memory are adequate. One new private tmpfs with **512MiB hard size cap**, 480MiB soft cutoff; original shared/scratch/parent /tmp mounts read-only. Resource floor host disk 1.15GiB; parent /tmp reserve 2.6GiB and host MemAvailable 4.2GiB. Nonmutating original estate checks; all new compiler outputs, cache, logs, new fixture and negative local controls exclusively inside the cap. No old stage/cache reused or modified, database/keys/funds, or live peers. Stop on first type/lint/regression/build/resource failure; no second native build or disabled failures. Record exact failing lane, leave new code explicitly unverified. New witness binary and fixture are ephemeral, not published.

Example (not executed here; root owns namespace tools and scheduling):

    W="$PWD"
    OUTER="$(readlink /proc/self/ns/net)"
    R="$(mktemp -d /tmp/row211-layout-XXXXXXXX)"
    unshare --user --map-root-user --mount --net --pid --fork --kill-child=KILL \
      sh "$W/storage-row211-layout-hardcap-plan-09/package/launch_once.sh" "$W" "$R" "$OUTER"

The launcher verifies fresh mountpoint name and emptiness, mounts capped tmpfs and guards parent mounts read-only. prepare_exact.py repeats every existing hash/ledger check and verifies PLAN.json before materializing the one exact 394-file worktree and local witness bytes. run_once.py runs guarded typecheck and two zero-finding lints, two **old small** VM regressions, then at most one fresh native release of unchanged existing row211.verify.main entry, and the pinned prior run_layouts.py source validated with the old manifest. These old VM checks are not new strict decoder VM evidence. The new integrated witness test is native only. Additional external sealed-handle privacy probes (report-as-handle type mismatch, forged private literals, private reads of new supplied reviews) and broader malformed scope tests not in fixture remain follow-up.

Expected (not executed now): 19 subprocess calls, four successful (old strict, old cross, two new cross). Four new layout reads at rev2/19, 420 case evaluations and 7,120 prefix refusals; 105 per rev, 93 full bincode controls (30 exact semantic matches,40 structural refusals,23 structurally valid wrong sealed scope),12 source-modeled03/04 controls (1 exact/11 refusal). Of 30 exact full matches per rev,10 original-emitted observations include repetition by two suites,20 synthetic legal map permutations. All source/evidence/owner bytes unchanged. Expected independent rev2/rev19 layout-read pins in PLAN.json. No physical full/state/current adoption permitting result or public network authorization.

Capture final exact observed lane receipts through stdout, not by copying a new DB. Partial/blocked runs return failure and FINAL_RECEIPT with completed lanes, no native verification claim if actual witness receipt or input hash checks are absent.

## Read-only preparation reproduction

    python3 -B storage-row211-layout-hardcap-plan-09/package/prepare_exact.py "$PWD"

Output must match PLAN.json byte-for-byte. It runs only in-memory Python source oracles and exact pinned private evidence checks; no compiler/database.

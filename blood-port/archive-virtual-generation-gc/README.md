# Combined original archival generation retention and staged-object GC

The previous native KBDVCOM1 virtual-state transaction gives the original
scope6 UTXO state, forward/reverse selected-chain maps, metadata, body
references and accepted-ID index **one** durable active pointer. A process
can die after creating some or all immutable successor objects but before
that pointer changes. This additive module reclaims only such exact
unpublished adjacent successor artifacts on explicit private archive-lab
copies. It protects every committed historical/rollback generation,
including content deduplicated across forward and inverse states. It is
not Kaspa pruning, historical retention shortening, live node storage GC,
or current-state admission.

## Exact scope and reference closure

The native store's original three revisions are low211, high320 and the
deliberate archive-only inverse211. The new independent source oracle
derives the exact per-generation reference closure from previously
verified original physical manifests:

- all 16 UTXO shards/state marker per revision and preceding state redo
  objects retained through committed history;
- all 104 forward/reverse selected-map page descriptors, including reused
  physical page objects and joint manifest;
- all metadata pages and manifest;
- the shared original body-reference object and per-generation manifest;
- shared original ordered accepted-source group object, selected
  accepted-ID reverse object and manifest;
- the combined virtual immutable manifest itself.

Every distinct immutable artifact has exact role-directory, basename,
length, SHA256, manifest/payload role and a 3-bit **reference mask** (bit
0/1/2 means referenced by that original generation). The union is 203
immutable files, excluding the sole pointer. Generated
`retention_ledger.blood` is hashes/lengths/names/masks only (no body,
WAL, raw capture or opaque compressed data). The independently derived
ledger pin is
`81193d00811c0cbcd02c5212b108ab8c644446d4514c051de8b3d5b6e4754c02`.
The native code recomputes the ledger pin and cross-checks expected
original shard/map object names, lengths and digests against its actual
opaque sealed joint plan, including unchanged reused map refs.

| Current committed lineage | Adjacent staged revision | Immutable files protected | Stage refs also protected | Eligible unshared stage objects |
|---|---:|---:|---:|---:|
| none | 0 | 0 | 0 | 82 |
| low211 | 1 | 82 | 28 | 69 |
| low211 + high320 | 2 | 151 | 45 | 52 |

Each complete staged successor has six new immutable manifests (combined,
joint, state, metadata, body, accepted) in the eligible set, plus exact
unshared payloads. Terminal inverse has no eligible next stage: it cannot
prune any prior accepted/rollback history. A partial stage may have fewer
or no manifests; the same exact theoretical next-stage inventory governs
eligibility. Any file referenced by *any* committed revision is protected
regardless of whether the active revision directly references it.

The native GC opens original ColdEvidence and exact VirtualStore from
actual final recorded candidate157 files and the two pinned original
source files. It fully revalidates all the previously committed KBDVCOM1
lineage and physical UTXO/map/catalog/body/accepted indices before
planning deletion. If the entire next stage exists, it also physically
re-opens that complete original staged successor under the old active
pointer and verifies the exact independently expected next virtual
manifest, without publishing it. Partial successor objects are checked
against the same exact source-bound, independently pinned artifact ledger
and native planned shard/map object hashes; absence alone is not
authority to delete an arbitrary file.

## Explicit lab authorization and guarded deletion

Only existing canonical absolute directories named
`virtual-commit-lab-gc-*` with the three original component child
directories are accepted. These are private disposable archive lab copies,
never the actual original virtual store or a live path. A caller must
supply an exact `VC-GC-LAB-AUTHORIZATION` regular file, 232 bytes:

- KBDVGC01 domain8
- original proof digest32, recorded candidate generation32,
  expected active combined virtual pin32 (zero only before revision0),
  exact adjacent staged virtual pin32, ledger pin32, GC plan pin32
- SHA256 of all preceding bytes.

Plan pin is SHA256(KBDVGCP1 || proof || candidate || active || staged ||
ledger), so the same authorized source-bound plan remains valid when a
previous process already unlinked part of its eligible set. It is not a
general deletion token. The authorization file and sole original
`joint-active.manifest` are never removed. The GC entry exposes only
plan/reclaim and supervised stable barriers, not a publication action.

Inventory checks only these four fixed directories, rejecting unexpected
names, future artifacts beyond the adjacent stage, missing committed
references, byte/digest/length mismatches, symlink/hardlink targets,
nonregular files, and more than 512 total entries (bounded private-lab
processing; Fs.list materializes entries before checking). Every present
file must belong to the exact published union or adjacent-stage closure.
The deletion plan is opaque; no arbitrary caller-supplied filename list.

For each eligible file removed (maximum96 per action), recheck exact
pointer, authorization and root+component directory identities (device/
inode), recheck exact single-link regular-file bytes/digest and mask,
unlink, stable sync its containing directory and verify absence. Unlink
order is exact pinned order: staged combined manifest first, then remaining
staged component manifests, THEN payload objects. All committed/shared
objects remain untouched. If process dies after any stable unlink, partial
cleanup can be safely replanned from the now-remaining expected objects.
After reclaim, rederive complete original published lineage and exact
plan; counts, protected refs and pointer must match. Repeated exact
reclaim with no remaining objects is idempotent. No concurrent writer
lock, arbitrary hostile filesystem race defense or actual power-cut
guarantee; single writer in these explicit private copies only.

## Native API and CLI

`kaspa.dynamic_store.virtual_gc_plan(root,VirtualStore,active,staged)`
returns opaque VgcPlan; `virtual_gc_report` describes exact eligible
relative names/counts/bytes and committed/shared counts. The only deletion
operation `virtual_gc_reclaim(root,store,active,staged,limit)` recomputes
the plan itself and returns before/after reports, exact removed count
and bytes, active unchanged. It cannot use a caller-minted VgcReport or
arbitrary raw marker as authority. Private raw guard and inventory
cannot issue deletion from an external package.

```
virtual-gc plan|plan-stop|reclaim|reclaim-stop \
   EXISTING_GC_LAB_COPY ACTUAL_CANDIDATE_PREFIX LOCAL211 COMPLEMENT319 \
   CANDIDATE_PIN EXPECTED_ACTIVE_PIN EXACT_STAGED_PIN LIMIT \
   --archive-virtual-gc-copy-only
```

Plan modes limit0; reclaim modes 1..96. Stop modes emit exact report after
stable before/after unlink condition, then block stdin for controlled
actual process death. The existing preceding `virtual-commit` native
binary can re-stage and publish the original adjacent generation after
GC; old authorization becomes stale after new publication. No new
generation issuer or extra active pointer is added by GC.

## Original Rust responsibilities and deliberate limitation

Pinned Rusty Kaspa v2.3.0
`consensus/src/pipeline/virtual_processor/processor.rs::commit_virtual_state`
atomically updates virtual state, UTXO diff and selected-chain path. The
Blood combined native marker already binds those historical analogues
and body/acceptance metadata. In Rust,
`consensus/src/pipeline/pruning_processor/processor.rs`,
`consensus/src/processes/pruning.rs`, and
`consensus/src/model/stores/selected_chain.rs::prune_below_point` deal
with actual consensus-authorized pruning and retention progression.
**This package does not port those deletion semantics:** it never
shortens a committed lineage, never follows a current pruning point and
never deletes a committed block/body/UTXO/acceptance object. The
pruning-position/finality/retention-authority work remains separate.
Original `database/src/access.rs` and `writer.rs` govern typed
RocksDB/cache batches; this is Blood-native immutable archive storage
and scoped orphan reclamation, not their production disk format.

## Reproduction

`oracle.py --check` independently derives original expected final file
bytes and exact per-generation references from the previously verified
native virtual archive recipes, emits only source hash/mask ledger and
exact plan receipt. `test.sh` uses the actual previous native emitted
204-file final original combined store, actual original candidate journal
and original local/comp files read-only. Lab copies reconstruct exact
previously observed staged/committed snapshots from those native emitted
bytes; no fake network/candidate proof and no new captured raw data.
Native GC tests real process SIGKILL before/after stable unlinks and
actual previous native writer re-stage and commit high and inverse on
cleaned copies. Independent physical verifier compares original actual
files unchanged and retained committed/shared files across the new
re-published copies. No binary, raw capture or opaque compressed payload
included in this source package. No sockets, no external peers, no current
state or real funds.

# Bounded original archival virtual-state atomic commit

The previous scope6 native engine committed the typed UTXO state and
forward/reverse selected-chain index under one joint marker, while block
metadata, verified body availability and accepted transaction-ID indices
were immutable independently validated advisory caches. This package
brings those exact existing physical artifacts under **one native durable
virtual generation**, with no alternative active pointer and no new
consensus status issuer. It is original historical Custom450 Devnet
skip-PoW archive practice, not current Testnet-10 admission.

## Real native source and exact commit boundary

The new executable's only initial proof inputs are the actual prior
157-file candidate observation journal (146 originally recorded native
messages, 108 actual bodies), original local211 source file and independent
row319-only complement. The distinct sealed ColdEvidence rederives the
actual original full321 context/state/sequence and prior accepted groups
with the previously independently verified retained acceptance source
patch. **No existing joint store, old UTXO store, metadata, body-index or
accepted-index store is an input.** The actual new store builds the exact
same already validated 16 UTXO shard/WAL and 104 selected-map page format
from the sealed proof, then uses the actual prior metadata/body/accepted
index derivation and physical writer/reader APIs. The original archive
source and candidate files are read-only.

The previous cold reader is only refactored inside this staged additive
workspace: its physical joint decoding/checks may bind the exact opaque
planned joint marker under a **private guard on the real old virtual
pointer** during staging. Pending internal readers cannot be exported as
an active view, raw marker bytes alone cannot create a proof, and all
publication APIs remain restricted to the original sealed archive. The
prior frozen stages/files are unchanged.

Each single-writer archival transaction:

1. Validate exact old virtual pointer (or absence on initial revision),
   independently known target pin, adjacent revision, original proof and
   all previously committed generation artifacts. Stale predecessor or
   wrong target refuses before any new writes.
2. Stage existing immutable typed UTXO shards and state manifests and
   selected-map changed pages/immutable joint manifest. Check matching
   actual physical rows, MuHash, original sequence, canonical checkpoint,
   and forward/reverse selected-map bijection and reorg path. No active
   marker changes.
3. Stage/reopen exact previously implemented metadata catalog (321 actual
   rows bound selected status), body reference index (321 canonical
   source locations, original candidate/source proof mandatory), and
   original accepted-ID selected index (936 exact ordered source groups,
   616 across original branches, actual selected occurrences). Native
   exact group/ordinal/ID and body-reference checks remain mandatory.
4. Derive the new combined marker from actual physically re-opened
   components and exact selected/UTXO/acceptance deltas; write and
   verify immutable combined manifest. The old pointer guard must still
   match. All staged future artifacts remain invisible as a new active
   generation, even when the complete new immutable manifest exists.
5. **Exactly one** stable write of the single active pointer at the
   existing physical joint pathname. Fresh re-open derives each committed
   generation from actual original source proof and every immutable
   component on its lineage, rather than trusting the combined pointer.
   Exact one-step retry with already committed target is read-only,
   validates original source and all physical objects, and returns the
   same generation.

If a later staged artifact conflicts, publication refuses. Previously
completed exact immutable staged artifacts can remain as orphans, but
the old active pointer and visible old state remain unchanged. No
multiwriter lock, hostile filesystem path-race protection, non-archive
issuer, production GC or actual power-loss claim. Stable-write process
death at explicitly supervised barriers is tested. This is bounded to
the exact original archive three-step route.

## One pointer format

The prior joint marker pathname `joint-active.manifest` now contains only
a **KBDVCOM1** 620-byte marker, byte-identical to the immutable
`joint-virtual-manifest-<digest>` for that generation. Existing
KBDJMAP1 joint and KBBSH001 state-only readers/writers reject this format
at the same pathname; valid legacy markers cannot enter this new
publisher. No extra active marker is placed in metadata/body/acceptance
directories. Their manifests remain immutable referenced content only.

Layout: 8-byte domain, LE-u64 revision and original row, 17 ordered
32-byte values (previous combined generation, block ID, original joint
manifest, UTXO state manifest, checkpoint, selected path, verified MuHash
root, original sequence, block metadata catalog, body index, body
reference object, accepted index, full retained acceptance table,
acceptance group object, selected reverse acceptance object, original
proof receipt, candidate generation). Then ten LE-u16 counts (UTXO,
selected path, accepted occurrences, ordinary, chain remove/add,
UTXO remove/add, accepted remove/add). Final SHA256 of all previous
bytes. Exact canonical encoding and independently pinned digest required.
Previous hash is zero only at generation0.

| Revision, archive row | UTXO | selected rows | accepted IDs | selected remove/add | UTXO remove/add | accepted remove/add |
|---|---:|---:|---:|---|---|---|
| 0, 211 | 203 | 69 | 68 | 0/0 | 0/0 | 0/0 |
| 1, 320 | 422 | 109 | 215 | 0/40 | 11/230 | 0/147 |
| 2, 211 inverse | 203 | 69 | 68 | 40/0 | 230/11 | 147/0 |

Original root211 `77a22f8a…0f38`, root320 `7524f943…693c1`,
inverse exact original root/sequence/path/accepted index; 107 ordinary
accepted occurrences removed by the inverse. All old immutable history
retained. New physical file counts including sole pointer: 83 → 152 → 204.

## Native API and CLI

`kaspa.dynamic_store.virtual_store_sources(dir,ColdEvidence,local,complement)`
returns opaque scoped VirtualStore and no active state until explicitly
reopened or committed. `virtual_reopen(store,expected_active_pin)`
provides exact original retained generation history/status,
`virtual_stage(store,previous,rev,target,level)` private archive lab
stage levels0/1/2 (before any immutable write / first immutable shard /
all target immutable objects + combined manifest); `virtual_commit`
does the exact single-pointer publication. The exposed stage report
contains no pending view; no arbitrary raw marker, root or accepted-state
claim becomes authority. Both source and active pointer rechecked.

Native command:

```
virtual-commit status|commit|before-stop|one-stop|all-stop|commit-stop \
  EXISTING_VIRTUAL_LAB_DIR ACTUAL_CANDIDATE_PREFIX LOCAL211 COMPLEMENT319 \
  CANDIDATE_PIN PREVIOUS_PIN REV TARGET_PIN --archive-virtual-atomic-only
```

The directory basename must be `virtual-commit-lab-*` and canonical
absolute, with existing canonical child directories
`block-catalog-lab-index`, `body-index-lab-index`,
`accepted-index-lab-index`. The native code cannot write any source
file or any old independent store. For status, pass expected active pin
as both previous and target; zero for empty status; revision must match.
The only enabled irreversible action is stable pointer replacement in
this private archive-lab directory after all typed checks. No socket
effects and no live/current state writes. Exact expected pins provided
by `oracle.json`; `vc_pins.blood` generated by `make_pins.py`.

## Pinned Rust counterpart and limitations

Original Rusty Kaspa v2.3.0
`consensus/src/pipeline/virtual_processor/processor.rs::commit_virtual_state`
applies virtual UTXO diff, versioned virtual state and selected-chain
change in the same RocksDB WriteBatch; `commit_utxo_state` persists
acceptance and multiset data. The original
`consensus/src/model/stores/selected_chain.rs::apply_changes` mutates
forward/reverse keys and highest index together, `utxo_set.rs` binds
typed UTXO writes, `virtual_state.rs` stores virtual overview, and
`acceptance_data.rs` binds original block acceptance. CachedDbAccess
and CachedDbItem in `database/src/access.rs` update caches during batch
preparation before the original final RocksDB write; this Blood design
stages immutable views and deliberately avoids making a new active
cached view observable before the stable pointer write. The combined
marker additionally binds existing verified body and acceptance indices.
This is a bounded Blood-native physical archive transaction, not
RocksDB disk-format compatibility, arbitrary live reorg, virtual
parent/sink determination, concurrent database, or pruning adoption.

## Reproduction

`oracle.py --check` derives all 204 exact expected files from independently
verified original reference codecs, root/sequence/state, selected maps,
and prior typed metadata/body/accepted recipes. `make_pins.py --check`
verifies the exact original compiled expected pin constants. `test.sh`
uses the real preceding actual candidate journal and exact two source
files from the prior isolated native capture. It builds this native source
and the exact previous cold accepted-index executable for same-path
legacy refusal (can reuse a verified previous executable). It makes new
private archive-lab directories only; no raw captures or opaque
compressed binary data included in this source package. Actual new
immutable objects and root are produced by Blood, not Python copies.
Python independently compares actual physical bytes and decodes the
three original state roots, selected forward/reverse maps and accepted
occurrence references. No public peers or current funds.

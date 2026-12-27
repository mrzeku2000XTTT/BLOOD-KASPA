# KIP21 native cold archive lane-proof query

Adds an original-style branch-store proof traversal over the previous opaque,
physically persisted archive-qualified SMT/UTXO image. This is distinct from
the earlier archive-dynamic-joint-rpc-lane-proof package: **no in-memory
rebuild from the accepted lane inventory**. It reads branch versions, lane
tips and metadata straight from the typed checked disk image.

## Implementation boundary

`archive_cold_lane_proof(image, headers, row, key)` consumes the previous
source-sealed `ArchiveTypedImage`, returned only by the authenticated
image decoder or native disk reader. It has a strict 657 archive floor
and accepts only 657 and 660. A later image may answer the known former
row. Branch and lane keys are searched for the exact canonical target
version, then its retained canonical predecessor. Score-key ordering is
the original inverted BE64 layout. A found tombstone is not skipped to
a stale earlier version. The two actual transitions update both existing
active lanes and all six tree branches. They do not contain tombstones;
this is not yet an arbitrary historical fork-aware RocksDB cursor.

Traversal follows pinned original `crypto/smt/src/tree.rs::prove`:
MSB key bits, branch-prefix keys, LSB-by-depth proof bitmap, internal
and collapsed node decoding, sibling reads, empty/foreign/matching
terminals, and canonical all-one tail. A present lane tip and version
score must recompute the persisted collapsed leaf. The generated proof
passes the unchanged prior independent Blood `proof_root` verifier.
It must reconstruct the actual stored root cell and the pinned native
sequence activity root. Read-only proof responses explicitly carry
`current_authority=false`.

The public original header source is checked by its complete prior
708,426-byte pin. For 657/660, the original child and exact selected
parent 655/657 header preimages are reauthenticated against their
block identities; the already qualified shortcut header is actual
original row456. The query re-folds the stored payload/context plus
actual shortcut and parent sequence into the original target-header
commitment. A malformed key, future/below-floor target, wrong source,
missing metadata, or corrupted branch refuses. The test harness
makes no modification to the active image files in the proof reader.

## Reproduction

Requires the fully materialized frozen main checkout
af165877c1a14147f301f0ef1d7136371c74806b, with the genuine public archive
and previously checked source fixtures; the ten directly used existing
source/fixture files were independently compared against newer main
22b2906cf8908b280af64f38af77d9c31dcde30d and are byte-identical.
Requires the separately tested archive-qualified-smt-joint-store
source package, Blood 0.0.22 native LLVM/Clang tooling on PATH,
Python 3 and private Linux user/network/PID namespace support.

    python3 verify.py --source /path/to/BLOOD-KASPA \
      --parent /path/to/archive-qualified-smt-joint-store \
      --work /new/private/work-directory --blood /path/to/blood \
      --receipt /path/to/report.json

The harness verifies the parent package SHA ledger, regenerates
original public fixture bytes, stages the prior sealed writer, and
extracts the previously verified pure proof verifier and shape routine
unchanged from the pinned existing source (only staged copies).
The old native writer must match both independently reconstructed
archive image files. A separate native process generates fresh proof
bytes by rereading the actual physical files.
There are no raw archive captures, binaries or generated database
files in this package.

The oracle uses the existing independent top-down canonical Python
proof generator, in the prior package whose 182 proof vectors matched
the actual compiled original Rust proof implementation. The 40 new
vectors are separately constructed from the original authentic lane
facts for these two archived blocks, instead of using outputs from the
new Blood reader. They cover four genuine lane members, 28 empty-branch
nonmembers and eight foreign-collapsed nonmembers. Twenty more queries
repeat the older version from its original physical base image, for
sixty exact native proof calls. The previously compiled Rust source
reference is pinned; Rust was not recompiled for these new vectors.
The new code is Blood-only at runtime.

## Limitations

Local archived Custom450 original explicitly skipped proof of work.
No current Testnet-10 authority, peer connection, mining, signing,
funds, generalized lane history, active-network RPC routing, import,
or durable writer change. The API returns a typed proof response
suitable for a later archive-only RPC binding, not a live RPC
server. Pure prefix tests execute in VM and native; physical proof
and full archive qualification execute natively. This is bounded
storage/consensus integration evidence, not synchronized-node status.

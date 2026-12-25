# TN10 bounded pruning snapshot staging and transactional review

This module composes the existing exact [pruning UTXO importer](../pruning-utxo-import),
[MuHash commitment](../utxo-commitment), UTXO key/value codecs, and
[local snapshot WAL](../storage-journal). It creates a **read-only
transactional staging plan** after a complete ordered transcript and full
declared root validation. No files are written or deleted, no pruning point
is adopted, no current state or accepted status issued, no network.
The private LocalPlan can only report content and replay its in-memory
journal bytes.

## Boundary and exact source

Official stable Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`:
- `protocol/flows/src/v10/request_pruning_point_utxo_set.rs` (SHA-256
  `b43282050f4672d614f1d5f6d766b462dfdf1b5555d2c657819c4f86e9c88f07`):
  exact request point checked between reads; ordered chunks, up to 1000
  rows, explicit Done and continuations.
- `protocol/flows/src/ibd/streams.rs` (`3fa33035e3c96e3939aaacdf4911fc4f0c981600b0fb0baeb410e7932a74a7a8`)
  and `ibd/flow.rs` (`c04e5ea78cb883f2b0b17ed9edf21a412efca6d161dfade41b7023001d0e7fc7`):
  observed complete stream and independently combined MuHash, following
  proof/trusted/SMT acquisition.
- `consensus/src/pipeline/virtual_processor/processor.rs`
  (`dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb`):
  import checks expected pruning identity and header UTXO commitment before
  actual position and virtual consensus updates.
- `crypto/muhash/src/lib.rs`
  (`0a7997c771bc56afadbef8d65d344f471f936852f3ed4cee0bf0626ac90f9aef`).

This is a local **content-review mirror** of those necessary checks, using
actual separate importer proof/authority boundaries unchanged. It is not
a new wire decoder, sender flow controller, actual protocol window state,
RocksDB WAL or production pruning importer. See predecessor modules for
their independently verified actual protocol/canonical MuHash arithmetic.
No actual current TN10 nonempty authenticated snapshot is available.

## API

- Manifest pins the header wire digest, pruning point and root, caller's
  independently supplied source-generation digest, exact ordered chunk
  SHA-256 roster and each row count. The manifest pin is domain-separated
  `KBPSMNF1`. This binds a local source receipt, not an assertion of
  upstream proof/MLS validity. Existing `pruningimport.Pin` is always
  constructed with **externally_authenticated=false**.
- `begin` verifies the exact independently expected manifest pin and
  existing actual canonical header identity/root. Initial private
  projection has only an archive-review marker `KBPSSTG1`, no UTXOs, no
  virtual-state or pruning consensus pointer. Actual previous WAL header is
  generated. A stage generation digest `KBPSGEN1` commits the exact
  manifest, revision, canonical image SHA-256 and complete journal SHA-256.
- `append` requires the exact previous generation, same point, next
  ordinal, pinned chunk bytes and correct cardinality. Uses existing
  canonical nested decoder and reencoder, strict increasing actual
  compressed physical keys across chunk boundaries, and the exact previous
  importer to stage incremental MuHash. The existing immutable snapshot
  validator and actual journal `encode_frame` create one local frame
  updating rows and the marker together. The sealed Stage exposes only
  counts/revision/generation; stale generation, altered/reordered chunks,
  duplicate or non-increasing keys, malformed/oversized chunks refuse
  without producing a new Stage.
- `finish` requires the exact final generation, point, full manifest
  counts and explicit empty nested Done. The prior importer rebuilds the
  complete original root and canonical artifact. This adapter re-inspects
  the actual artifact, confirms every physical row of the staged image
  matches the independent canonical full-row image, and creates a final
  marker `KBPSFIN1` binding manifest, declared root, exact artifact digest
  and row count. Actual full journal replay must match the exact final
  image, frame/revision count and valid byte length, with no incomplete
  tail. Only this sealed LocalPlan exposes copies of the original checkpoint,
  full WAL, final image and review artifact. `review_replay` checks the
  exact committed generation on later replay and rejects foreign data,
  incomplete tail and corruption. `current_adoption_allowed` always
  returns false; no authority issuer.
- Limits: 127 rows per local frame (one marker replacement consumes a batch
  slot), 255 rows total (one marker consumes a snapshot slot), 16 local
  chunks, 2 MiB local WAL. These are intentionally bounded lab partitions,
  not negotiated upstream peer chunk counts or production storage limits.

## Verified actual data and negatives

The genuine configured TN10 genesis header
`f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370`,
empty root `544eb3142c000f0ad2c76ac41f4222abbababed830eeafee4b6dc56b52d5cac0`,
one explicit local empty chunk and Done produce revision 2 (one chunk
frame and terminal frame). Independent final image SHA-256:
`d7f276b36a667f31a392f3710ba10b6b8572065385141bb5d1e1a0e818ad737f`.

The genuine nonempty positive is **original historical Custom450 Devnet
skip-PoW archive point206, not current TN10 accepted state**:
`7e8da42b8fc06848695a2146822144978af24edc3cbdc18554e58d9c60afd860`.
From the previously independently reconstructed 198 original accepted
past rows and original header, the check-only pinned source generator
re-derived the exact public canonical bytes using libprotoc and recomputed
the original MuHash root
`1daf1e647c567efc8946989647ec121efa636710ab7bb94feba62efe844f35a1`
using the existing independent Python public MuHash oracle. For this
lab the canonical whole wire chunk is split into two 99-row chunks. Their
concatenation exactly matches the prior full original-row canonical
chunk; they are **not captured network frames**.

The original previous artifact SHA-256
`f778a84f9f4d4515d24a4408b15148c47ed5b76f339c12a25d70122417b7d5ab`
matches after complete staging. Two local chunk frames and one terminal
marker frame recover revision 3 and the independently generated final
canonical physical image SHA-256
`0040ea2cda1b020e0ce79b3ea850700ad0f1892ca180ba36bf7974ed18f0618b`.
No files were created by this plan and no skip-PoW history can be adopted.

Negative checks include stale generation, incorrect point/ordinal/count,
reordered exact chunk roster, pinned duplicate/reversed row input on the
clearly labeled older synthetic 3-row fixture, incomplete declared target
root, premature/nonempty Done, truncated/interior-corrupt WAL and wrong
terminal generation. The external privacy probe checks the sealed plan.
This is actual existing MuHash/WAL execution plus independent original
archive arithmetic/physical receipt parity, **not** a new full compiled
Rust consensus or DB comparison.

## Reproduce

Use verified Blood 0.0.22 and compatible clang/lld, Python 3 and already
installed protoc (3.13.0 in the verified environment); the exact hydrated
pinned reference checkout and public archive fixtures must already be
available:

```sh
python3 -B verify.py --source /path/to/pinned-hydrated-source --blood /path/to/blood
```

The runner enforces the five upstream source hashes above and all exact
used predecessor source-file pins in SOURCE-SHA256.txt, reruns the prior
historical generator in check-only mode, verifies the actual public
archive root separately, and compares the independent generated fixtures.
It stages only source copies in a temporary workspace and runs check/lint,
the small genuine-genesis VM test, native full tests and compiler privacy
probe. No online installation or state write.

**Remaining North Star gate:** establish genuine current TN10 processing
pruning point, exact trusted data/MLS/SMT and accepted-past UTXO evidence
with actual consensus history, then bind a separately authenticated real
state-storage transaction to the native node. The present plan binds
content and complete staging, not the missing authority or a network
sync.

# Archive IBD: verified historical state into durable Blood WAL

**Historical Custom450 skip-PoW archive only, not a current network
state or a live virtual state database.** This source-only staged adapter
connects the actual isolated network IBD transcript to the existing
canonical archival 16-shard storage engine. It is intentionally separate
from the frozen earlier packages.

The input is the actual independently verified 139-message native local
loopback transcript, packing exactly 115 received original archival bodies
and 5 header chunks, plus the independently pinned 205-body local complement.
Ordinary IBD and accepted-past state replay run through the prior verified
`archive-ibd-proof-backed-replay` implementation. No received body fixture is
embedded in this executable. Its existing opaque proof now also retains
the genuine pruning snapshot206, checkpoint320, historical query object and
body authority **in this staged copy only**, with typed archive-only accessors.

The existing `archive-sharded-state` engine is reused, preserving the
`KBBSH001` 801-byte manifest, `KBBREDO1` shard objects, `KBP10DB!` checkpoint
and `KBPWAL01` checksummed canonical redo format. New distinct scope3 is
restricted to the two exact proof-derived 206/320 endpoints. The adapter
does not accept caller-supplied UTXO rows, a current-state boolean or a
root string as authority. It computes canonical physical records and MuHash
at both endpoints, permits only the exact forward and inverse plans, and
recomputes MuHash over reopened physical disk values. The disk manifest
includes the selected block ID, UTXO root, sequence commitment, predecessor
manifest and every shard object digest. Immutable redo objects are staged
and verified before one stable pointer update. A repeated same exact plan
is idempotent; wrong or stale generation is refused.

| Local archival generation | Original row | UTXOs | independently expected manifest SHA256 |
|---|---:|---:|---|
| Initial | 206 | 198 | `28092eeb0f30db29b7b6a7d763f0bf0ee55cdba6da0079b43340d398bc424fe8` |
| Forward | 320 | 422 | `47d72db892206c7ed9bc18c1543fcd296582a346462f2883b4854ab0a5a0a29c` |
| Inverse | 206 | 198 | `d4c402aada9b1aec727c2dbc8f9a1e04eee74918840e8e8f72caf08caa352063` |

The existing replay verifies the original source transitions before the
journal commits the exact net delta, not 114 newly streamed incremental
WAL commits. This is a single-writer private archival laboratory. The
controlled actual process-kill test is not a power-loss or mid-pointer-write
test. Minimal retained proof metadata alone remains insufficient for current
history; this adapter uses the complete original archived source reconstruction
from actual transport plus local complement. No public peer network,
current IBD synchronization, current admission, mining, signing or real funds.

## Reproduce

Use pinned Blood 0.0.22 and Clang/LLVM 19 stable checked native toolchain. The
prior historical later receipt is materialized locally from its compressed
checked source by `test.sh`. Obtain the real native two-process raw receipt
using `archive-ibd-witness-loopback`'s actual transport runner, or the saved
verifiable actual receipt. Do **not** substitute generated expected traffic.

```sh
ACTUAL_ARCHIVE_IBD_RECEIPT=/path/to/ACTUAL-ARCHIVE-IBD.json ./test.sh
```

The harness regenerates only the local complement, packs actual received
frames after checking every original wire digest, stages all exact source
files (see staged SHA manifest), runs compiler check, lint, VM/native
tests, cross-package privacy probes, real native process crash/recovery and
independent exact physical serialization/MuHash oracle. Set
`KEEP_WORKSPACE=1` to retain generated temporary paths, or
`OUTPUT_RECEIPT=/path/to/verification.json` to copy verification results.

Compiled CLI (explicit isolated archival prefix; fresh proof validation
on every process):

```text
archive-ibd-durable MODE PREFIX LOCAL LOCAL_SHA TRANSCRIPT TRANSCRIPT_SHA --archive-skip-pow-only
MODE = seed | status-low | stage | advance | status-high | inverse | status-inverse
```

The `stage` command is a deliberately controlled private crash-test barrier,
not a normal interactive synchronization command. It stages two immutable
redo files and then waits for stdin, keeping the old active pointer.
`advance` consumes the already-verified scope3 forward journal plan.
`inverse` applies its exact historical inverse as revision2, without
pretending row206 revision2 equals revision0. Each status reopens and verifies
all actual shard images, recomputes the root, and returns exact commitment
identity and explicit false current admission/state-write flags. Other
scope commands fail closed.

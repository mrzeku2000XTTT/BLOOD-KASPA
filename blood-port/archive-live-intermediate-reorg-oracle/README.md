# Independent original archival virtual-milestone physical oracle

Companion to the distinct `archive-live-intermediate-reorg` native Blood package. Original Custom450 Devnet skip-PoW archive, pinned Rusty Kaspa v2.3.0. **Archive-only local test, not current consensus, live state, historical peer capture, wallet, mining or funds.**

## Exact original data, independent physical bytes

`oracle.py` starts from the prior independently verified point206 pruning snapshot and row320 state reconstruction (`archive-ibd-durable-state/oracle.py`) and original public archive headers. Additional actual original typed accepted-past rows256,257,319 are read from the independent historical transaction replay source receipt. For all states recompute exact header ID, declared UTXO/sequence commitments, row count and independent MuHash; independently reconstruct selected ancestry and exact checkpoint and selected-path pins. The full original topological virtual selection reference confirms the 256→257 reorg. No Blood output is used to choose expected physical bytes.

Scope4 `KBBSH001` manifests and `KBBREDO1` canonical 16-shard objects use the prior verified physical encoding, exact independently derived `KBP10DB!` snapshot and `KBPWAL01` redo old/new images. Every shard gets a revision-specific object. Revisions are exactly:

| Revision | Original row | UTXOs | Selected path from prior |
|---:|---:|---:|---|
| 0 | 206 | 198 | Verified original pruning snapshot |
| 1 | 256 | 292 | common206, 16 added |
| 2 | 257 | 295 | common241, 5 removed and 5 added |
| 3 | 319 | 421 | Original local-complement sibling, common257, 25 added |
| 4 | 320 | 422 | common316, remove319, add320 |

Original 256→257 physical state delta has 26 removals, 29 additions, including original same-key DAA updates. Final319→320 has seven removals and eight additions. The original row319 is authenticated by the independent prior local archive complement, **not claimed as received remotely**; the last actual ordinary receive reaches row320. Every exact immutable object/manifest pin, image, revision, count, path and original state commitment is in `oracle.json`. 85 unique immutable objects, 86 files with active pointer. No physical inverse route or new current-state issuer.

## Independent actual-process harness

`verify_reorg.py` runs actual native Blood producer and upgraded same-running receiver exclusively in a fresh isolated PID/network namespace. Only loopback; exact previous original same-stream 459 application envelopes (including actual KIP21 SMT), complete native protocol and raw source equality, all actual outbound requests equal producer-observed request bytes and independently parse official protobuf schema. Significant remote raw/hex envelopes absent from consumer inputs and both binaries. No prepacked transcript provided to native consumer.

The controlled actual SIGKILL test waits until the receiver has passed prior actual SMT/body/depth/virtual archival gates, committed g0 and g1, and durably staged exactly first two g2 redo objects. The consumer emits an exact g1 status while still live/blocking stdin; independent harness verifies all eight proof files, 35 committed-state files plus two staged redo files, and old active pointer. Kill real receiver, then use a fresh actual full459 native receive to resume exact remaining generations, then another cold actual full receive must be idempotent. A separate copied final store with damaged old immutable g0 manifest must fail closed without a new state publication or file mutation. A separate exact valid prior scope3 state prefix also must refuse the new scope4 writer without changes. The intact scope4 store remains exact.

Rebuild source oracle (`--check` verifies exact pinned JSON; optional `--emit` emits original expected physical fixture bytes only for comparison):

```
python oracle.py --check
```

Native test runs from the production package's runner, after native compilation and verified original local source/producer fixtures. The harness compares native actual durable bytes, not source fixture files supplied as state. Crash boundary is between actual stable writes, not simulated power loss/inside-fsync or arbitrary concurrent writers.

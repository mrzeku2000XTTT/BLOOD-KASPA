# Root-pinned archived native mempool candidate checkpoint and restart

Adds a native **content-addressed durable candidate checkpoint** to the previously verified archive-mempool-lifecycle sealed Session. Reconstruct a local archival pool after process loss from the exact original durable UTXO generation, complete typed state and observed native historical ChildProof intervals plus previously saved canonical candidate bytes. No production current state, wallet, live peer, transaction signing, broadcast or submission. Current official mempool RPC continues to return explicit unsynchronized/unavailable error; this separate fixture API/lab is never connected to it.

## Storage and recovery semantics

- `save_archive_mem_checkpoint(session)`: verify actual current archival head and prior opaque session invariant, serialize only ordered tracked canonical candidate bytes and identity/full hash, selected archive block/root/count, current durable UTXO generation and revision, policy, independent observed archived acceptance-path digest; never store a cached “ready”, orphan, accepted, fee or availability flag. Candidate limit32; each canonical raw transaction <=65,536 bytes, entire object <=2,101,248 bytes. Encodes KBAMEM01 with canonical fixed-width LE, length-prefixed raw bytes, trailing SHA256 of prefix and external SHA256 of complete bytes. Each generation saved as `<archive-prefix>-fixture-mempool-<digest>`. Exact read-back with bounded nofollow and stable durable write; identical existing file idempotent, different/corrupt existing file refused. No global mempool active pointer or overwriting older candidate objects.
- `restore_archive_mem_checkpoint(path,witness,proofs,policy,pin)`: exact caller-provided saved digest is needed, not arbitrary latest-file selection. Read immutable file and verify both digests/length bounds, actual durable state reopened with sealed Witness and original ChildProof endpoint, reconstruct full availability proof from typed disk rows, require byte-identical root, generation, revision, policy and selected observed path pin. Verify every canonical candidate's independently computed transaction ID and full hash, reject duplicates, and rebuild prior bounded pool with existing signature, contextual mass, UTXO membership, maturity, policy, conflict and accepted-history validation. Observed accepted IDs/full witness differ if actual archived full differs; do not trust cached status from disk. Recompute same canonical checkpoint bytes, verify head remains exact and return opaque sealed Session. Caller digest itself is not authority and no cryptographic provenance of prior observation is inferred from arbitrary external bytes.
- `query_archive_mem_checkpoint(session,expected_root,id)`: after fresh actual head check, returns read-only exact tracked view or absence in **this local fixture candidate set**, never current network mempool presence/absence.
- Old checkpoint object may still be readable from disk, but **cannot** restore at a different active durable generation, even after rollback to identical root/count with newer revision. The serialized archival fixture store is not a current concurrent mempool journal, not automatic crash-completion of an unacknowledged write, not authenticated live data and not actual historic observed mempool. Existing active UTXO durable commit controls the root. Candidate checkpoint can be stale/refused; explicit save of new generation is separate. Only caller-confirmed expected digest and actual sealed proof can resume the fixture, no hidden fallback. Local disk path is caller-provided verified old archive prefix; no external locations/active state written.

## Real historical regression

Original public Rusty Kaspa v2.3.0 Custom450 Go-origin skip-PoW archive, same actual proven prior source4994→4996→5000, 6,816/6,820 UTXOs. Existing actual prior public archive source candidate and typed accepted receipts are pinned. Python oracle constructs exact four 1,497-byte checkpoint objects from previous independently verified durable root/marker and accepted source receipt pins, same four original canonical signed candidate bytes and known permissive lab policy.

| Revision | Original row | Ready | Counterfactual orphan | Accepted tracked | Checkpoint SHA prefix |
|---:|---:|---:|---:|---:|---|
| 0 | 4996 | 3 | 1 | 0 | 87e193d4 |
| 1 | 5000 | 1 | 1 | 2 | 3ecbb0b4 |
| 2 | 4996 | 3 | 1 | 0 | e70d3d79 |
| 3 | 5000 | 1 | 1 | 2 | b6d5fe84 |

Two actual originally signed source4996/source4995 IDs become accepted under genuine actual child5000 receipt; rollback makes both valid ready again and redo accepts again. Source5000 own candidate remains fixture ready on both roots; public earlier row1984 input absent from both complete accepted-past states and remains **counterfactual local** orphan with unknown fee. No exact historical observed mempool claim. Source transaction fee1 in local permissive profile is not a current relay-policy claim.

Native test verifies exact byte oracle at every step, idempotent save/restore, read-only query and missing ID scoped to local fixture; wrong root or wrong policy/history, stale digest/revision even after same-root rollback, invalid/missing pin, false root with recomputed checksums, wrong candidate full hash with recomputed checksums, duplicate ID with recomputed checksums, corrupted trailer, stale session, previous-generation digest, and actual durable prior generation recover/refusal. Four immutable checkpoint file objects retained. Source checkpoint receipt is public values only; still not trusted unless actual sealed state validation succeeds.

## Reproduce

Pinned Blood0.0.22 and LLVM/Clang19 native, official public source corpus, Python3, Linux isolated net/PID namespace. No VM claim for real disk operations.

```sh
python3 blood-port/cli-replay/fetch_public_corpus.py
TMPDIR=/path/to/isolated/workspace blood-port/archive-mempool-checkpoint/test.sh
```

Materializes exact prior compressed original public archive fixtures, independently rebuilds the byte oracle, stages exact previous source and checkpoint overlay (76 files), tests actual native disk and sealed pool, privacy probes, then builds separate source-only offline `checkpoint_driver.blood.entry` lab and checks fresh native subprocess restarts in no-network isolated namespace. Test-only helper definitions copied into lab stage, never current node. No binary included in this package, no current pool/authority claim. Exact generated byte pins and source hashes in checkpoint-oracle.json and component manifests.

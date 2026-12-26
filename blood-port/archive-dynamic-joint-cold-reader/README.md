# Cold native reader of the actual scope6 dynamic joint archive

This separate Blood 0.0.22 native CLI joins two **already produced actual
historical stores** and the original independent local source, with no live
network receive and no state publication. It does not turn a recorded candidate
into live `Acquired` or the live receiver's `ArchiveProof`.

1. Open the actual previous `archive-dynamic-candidate-journal` final 157-file
   evidence store at exact candidate generation
   `5b93c11b8e8a1271620254bb55d7b0d04be49321e9a28ee771e06d61302accce`.
   Reopen all 14 manifests, exact content-addressed app envelopes and
   provenance edges, rederive original local211 proof and every dynamic locator,
   header and body transition. The final observed 146 app envelopes (26
   requests/120 responses), 112 headers (4 exact local echoes), 108 canonical
   full bodies, 216 transactions and 14 body batches match the original
   actual native recording. The structural candidate still grants no live
   receive claim or state validity.
2. Reconstruct the exact original bounded Custom450 Devnet skip-PoW
   chronological source from local original 211 bodies, the 108 canonical
   recorded remote bodies, and the mandatory independently source-pinned
   local original row319 + identity roster. Original row319 was **not**
   received and is outside high320's DAG past and selected chain. Exact
   complete original 321-block context (genesis plus 320 bodies) is revalidated
   by the existing native archival context/accepted-state engine and
   `archive_history.bind_verified`; root, sequence, canonical body identity,
   selected path, local checkpoint and exact 11-removal/230-addition diff
   match independent original pins. The separate `ColdArchiveProof` is
   scoped to original archival replay only. It cannot be substituted for the
   actual live receiver type or a current proof.
3. Reconstruct the exact prior scope6 read-only joint plans from this cold
   proof, then open the actual native scope6 156-file state/selected-chain
   store created by `archive-dynamic-joint-replay`. One `KBDJMAP1` pointer
   binds immutable 16-shard `KBBSH001` state manifest and 104 selected map
   pages. Reopen all actual committed generations; verify original immutable
   redo objects, prior preimages, page-local revisions, exact image digests,
   MuHash from physical UTXO values and both physical mappings (height→ID,
   ID→height), including reverse removal of old selected IDs.
4. Independently reconstruct canonical UTXO record bytes from disk,
   recompute every original `BHARCHCP1` domain-separated checkpoint receipt
   using sealed original block metadata, and compare actual decoded canonical
   row and selected-ID arrays across the deliberate inverse. No write is
   needed to prove exact recovery.

The source-stage overlay removes the live receiver entry and proof issuer,
candidate-journal publication functions, and scope6 joint publication
functions. Reader-specific proof and range types are distinct from the
production writer. The CLI manifest declares only Fs, Env, Stdio. The
independent cold test also runs in a separate network namespace with no
external route or new P2P connection.

## Actual historical generations

| Rev | Original row | Physical UTXOs | Selected IDs | UTXO change | Joint generation |
| --- | ---: | ---: | ---: | --- | --- |
| 0 | 211 | 203 | 69 | Initial | `f165ccbbfd75293b6ddbf464508450c6febba13b544c54c1bfb4813869a69e73` |
| 1 | 320 | 422 | 109 | −11 +230 | `d4a04720577cc1f6b1ce2fb847993d846576c5568ca5a4216ee63ea364a9baa7` |
| 2 | 211 | 203 | 69 | −230 +11 | `f208ed0d474ddf306c5d0e503257e0a5668dc93d27b52d1e74febef17e3898d7` |

The original physical roots are
`77a22f8a1310c90ef3133deaa228c9a40c5f3d8e32afa0acb6ce2620a39c0f38`
(row211) and
`7524f943ed2312e2395236e0b86ce33a59ba7b225a71650a554f0e2f6ea693c1`
(row320). The deliberate inverse has original low root, original low checkpoint
and byte-identical sorted UTXO and selected-ID arrays, **distinct** current
physical manifest identity within this archival scope. It is an archive-only
rollback control, not an observed live network reorganization or current
selection/adoption.

## CLI and read semantics

```sh
# queries.json: [["status"], ["chainPage", 0, 128], ["utxoPage", 0, 128]]
python make_query.py --candidate 5b93c11b8e8a1271620254bb55d7b0d04be49321e9a28ee771e06d61302accce \
 --active f208ed0d474ddf306c5d0e503257e0a5668dc93d27b52d1e74febef17e3898d7 \
 --joint f208ed0d474ddf306c5d0e503257e0a5668dc93d27b52d1e74febef17e3898d7 \
 --state 5de6766f75fb890942f0abd67e96422130370a3fa279e81d1e0613e04c7e2544 \
 --checkpoint c2da9a87393d8cebee9d97e6a867e2983eaf7b3de9e7acc6261dacec6f87cec2 \
 --revision 2 --queries queries.json --out query.bin
reader query /actual/candidate/prefix /actual/joint/prefix local-prefix.bin \
 local319-archive.bin query.bin --archive-skip-pow-only
```

Use historical mode only with an exact pinned requested revision and independent
expected active joint tip. Query tape `KBDJQR01` is magic8 + five 32-byte
candidate, active joint, requested joint, state generation and checkpoint pins;
mode byte (0 active,1 historical), revision byte (0..2), LE u16 number of
queries, then typed fields: status1; height2 (LE u64); id3 (raw32); chain page4
(LE u64 ordinal + LE u16 limit); outpoint lookup5 (txid32 + LE u32 index);
UTXO page6 (LE u64 ordinal + LE u16 limit). Max 4,096 bytes, 32 queries,
128 rows per page and 1,024 aggregate page limit. UTXO pages contain exact
canonical preimages sorted by raw transaction ID then numeric output index.
Lookup missing returns null, not a current spendability claim.

The native reader validates all historical generations at open. Further
calls re-read addressed map/UTXO objects, replay exact redo images, crosscheck
both physical index directions on selected lookups/pages and compare prior
authenticated values. Each query checks current local archive pointer and
all previously bound immutable joint/state manifests before and after; final
candidate re-open and joint generation guard happen before any JSONL output.
A later invalid query emits no partial result.

## Bounds and reproduction

Only the original pinned isolated historical scope6 proof is supported.
No production database, full current MLS/trusted proof, external sync,
current spendability or state admission, signing, funds or live receive
claims. No physical write or lock by the CLI; not a concurrent-snapshot
isolation/power-loss guarantee against arbitrary malicious file replacement
after the final check. Explicit historical rollback is not current adoption.
The actual previous scope6 writer's supervised process crash test is separate.

`BLOOD=/verified/blood ./test.sh FRESH_SCRATCH LOCAL211 ROW319_COMPANION
ACTUAL_CANDIDATE_PREFIX ACTUAL_SCOPE6_PREFIX` with native Clang19 environment
rebuilds exact frozen previous sources and new cold reader, runs isolated
fresh-process tests and verifies cross-provenance against three actual native
recordings and both actual persisted stores. No source proof from a simulated
successful local store is used.

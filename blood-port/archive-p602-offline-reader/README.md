# Read-only native point602 archival journal reader

This additive native Blood 0.0.22 CLI opens the **actual prior scope5 journal** from
`archive-p602-durable-replay` and `archive-p602-durable-oracle`. It does not receive
network traffic, apply a new state transition, publish a manifest, or create a
second journal. It uses the same 16-shard `KBBSH001` manifests and `KBBREDO1`
objects, with the same sealed proof-derived authority.

The original native 333-message isolated transfer was recorded by
`archive-p602-ordinary-replay`. The offline reader must receive the actual exact
recording, not newly generated or substituted response frames. `KBP6CAP1`
preserves every direction byte and complete envelope; its SHA-256 is
`a00c148d8c22abf2e8081b8057be738dd8c6b51e0b86b0583dcb2eba53136018`.
It replays the existing exact consumer and checks every outbound transition
against the observed request bytes. The original bounded 657-body archive
replay uses actual received body envelopes and mandatory independently pinned
local original 602-body complement, not any disk-derived authority.

The existing native scope5 reader validates each committed manifest, exact
shard object SHA/length and old base image, replays the durable redo, checks
canonical values against the opaque original archive witness, and reconstructs
the complete UTXO MuHash. This new reader additionally decodes canonical UTXO
preimages from the physical recovered values, recomputes the independent
count+length-record SHA-256 checkpoint pin and length-record ordered digest, and
derives the exact adjacent remove/add counts. It verifies revision 2 restores the
entire sorted revision 0 record vector byte-for-byte, not just its root.
Generation identity differs even when logical state is equal.

## Verified original scope and explicit inverse

| Revision | Original archive row | UTXOs | Removed | Added | Generation SHA-256 |
| --- | ---: | ---: | ---: | ---: | --- |
| 0 | 602 | 987 | 0 | 0 | `65b9216cfc502809d434c1d5db6139924083ecea77c572cb604f3fddeeb98905` |
| 1 | 657 | 1096 | 6 | 115 | `e74146e2dabd07f29cf4324ed28be4f61a19dc3f9013bbb70dd1e5b085e438c9` |
| 2 | 602 | 987 | 115 | 6 | `96169942eaba0246aff605fcc315277f44a13dc998fa67fe90d129a9d6815d61` |

Revision 2 is an intentional archive-only inverse exercised by the prior native
writer. It is not a claim about an original network reorganization or current
pruning-point adoption. Original archive row 657's declared pruning point is 206;
the original p602 snapshot and historical proof alone do not authenticate current
trusted history. The reader recomputes physical roots
`f975b3bf10b3768557b7e66fc5a8e3ec04d275346672cdd3e45d5247806d3085`
and
`4e0128e59495feac9b205387e94090c0420437e64c59df158597cb66032e9d85`.
All records have **unknown current spendability**; all returned status explicitly
marks archival-only and refuses current admission and active current state writes.

## Invocation

Use the previous native scope5 verified actual 52-file prefix. The compilation
stage is deterministic and pins every prior source. No producer or network CLI is
included in the new entry workspace. The native reader declares only Fs, Env,
Stdio caps and never calls a writer.

```sh
python pack_actual.py --out actual333.bin
# queries.json: [["status"], ["page", 0, 128]]
python make_query.py --active-pin 96169942eaba0246aff605fcc315277f44a13dc998fa67fe90d129a9d6815d61 \
  --generation 96169942eaba0246aff605fcc315277f44a13dc998fa67fe90d129a9d6815d61 \
  --checkpoint ffe22de1d3095d116e1a474a40820446248517f678798ecfe59df3d932e5f081 \
  --revision 2 --queries queries.json --out query.bin
reader query /isolated/path/state archive.bin smt-context.bin headers.bin \
  metadata.bin local602.bin actual333.bin query.bin --archive-skip-pow-only
```

The only accepted explicit mode is `--archive-skip-pow-only`. Historical mode
requires `--historical` when making a query tape, a verified requested historical
revision and independent exact active tip pin; ambiguous or stale active requests
refuse. The CLI emits JSONL only after the complete bounded query and final
manifest-pointer recheck, so a later invalid item returns no partial answer.

`KBP6QR01` query tape: 8 magic bytes; 32-byte expected active pointer digest;
32-byte requested generation; 32-byte requested checkpoint; mode byte (0 active,
1 historical); revision byte (0–2); LE u16 number of queries (1–32).
Tags: 1 status; 2 lookup (raw txid32, LE u32 output index); 3 page (LE u64
offset, LE u16 limit). At most 2,048 tape bytes, 128 rows per page and aggregate
1,024 requested rows per batch. Page returns exact canonical UTXO preimage hex
ordered by raw txid plus fixed LE u32 output index. A missing lookup returns null;
it is not a current-chain absence proof. Full low/high rows can be paginated
across multiple batches. The query returns original proof identity, root,
sequence, checkpoint, requested and active generation, ordered digest, physical
image digests, historical archive inverse and explicit current refusal.

## Recovery and limitations

The open re-verifies all committed generations through the independent active
pointer. Disjoint stage objects are never selected as state. Each operation checks
the pointer and all prior immutable manifest hashes before and after; addressed
data pages are read again, exact object SHA/replayed image verified against the
already bound state. This is an offline read-only proof-anchored diagnostic with
bounded inputs, not a concurrent database transaction or filesystem lock. It
cannot guarantee arbitrary concurrent malicious replacement after the final
check. It does not assert production crash durability beyond the previous actual
process crash test, power-loss behavior, physical pruning, current consensus,
wallet balances/spendability, signing, or network sync. Only original Custom450
skip-PoW archival scope5 is supported; no generic current state issuer.

For reproduction set `BLOOD` to verified 0.0.22 compiler and native Clang19
environment, then `./test.sh FRESH_SCRATCH PRIOR_P602_INPUT_DIR ACTUAL_SCOPE5_PREFIX`.
The previous actual scope5 run must provide the real 52-file prefix; the test
copies it into private scratch and never creates a simulated positive store.
The test runs actual fresh native local processes in a new network namespace
with no external routing, independent CRC+redo decode and MuHash comparisons,
and byte-hash checks of all actual original and separate test copy files.

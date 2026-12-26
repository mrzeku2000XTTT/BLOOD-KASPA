# Durable original p602 → 657 → 602 archive lab

This distinct **scope5** state adapter extends the frozen 333-event native p602 ordinary receiver. It uses the *same* opaque original archival `StateProof`; a narrow staged extension retains the two complete typed endpoint record sets already verified in the actual receiver's bounded original 657-source replay. No second transaction/consensus replay, no extra synthetic state and no caller-provided row/root claims. It uses the original existing 16-shard `KBBSH001` manifest and `KBBREDO1` checkpoint/WAL codec, root checks, deterministic reversible net diff, stable immutable objects before one active pointer. The original frozen scope1/2/3/4 packages and the separate joint map are untouched; the new explicit fixed scope5 route cannot be opened from a prior scope.

| Revision | Original historical fixture row | Full UTXOs | Operation |
|---:|---:|---:|---|
| 0 | 602 | 987 | independent original acquired point |
| 1 | 657 | 1096 | complete 55-row original range |
| 2 | 602 | 987 | explicit archived inverse |

The original Custom450 source uses **skip-PoW**. The acquired p602 fixture is independently pinned, not selected by comparative compact MLS; the actual pinned upstream compact p402→602 comparison did **not** show superiority (see `../archive-pruning-compact-adoption-guard/VERIFICATION.json`). Original row657 itself declares earlier point206 and does not authorize a pruning rollback. Independent local original602 complement is mandatory for body state; actual received proof/UTXO/SMT alone does not grant trusted historical context or accepted-past authority. This path validates exact original historical evidence and an isolated archive state journal, **not adoption**, public-peer synchronization, current-state activation, funds, or the live virtual DB. No current admission/writer capability is issued.

The actual same-running native client receives 333 original independently checked application envelopes, verifies point root and KIP21, exact bounded future headers/bodies, independently pinned local ancestor body complement, original accepted-state and sequence commitments, then asks `p602_range` to derive the two opaque historical checkpoints. The route reopens and replays each immutable previously committed shard and predecessor manifest, rebuilds exact MuHash from actual physical values, and checks all image digests. A controlled lab barrier optionally commits rev0 and first two stable immutable rev1 redo objects; the active pointer still names rev0 and no next authorization or commit can occur if stdin closes. Fresh actual native acquisition and same proof are mandatory on each re-open and transition. `run` does not silently restart after explicit inverse; `reverse` and `status` are idempotent. An original fixture proof can be replayed offline by explicit callers; it is not itself network-origin authentication. The same process's actual transport and local historical scope checks independently precede publication.

Server entry: unchanged verified previous p602 ordinary native producer. Client entry: `kaspa.archive_p602_client.main`, arguments `PORT 11 ACTION archive.bin smt-context.bin headers.bin metadata.bin local602.bin PREFIX --archive-skip-pow-only`. Use a separate scratch prefix only. Supported `ACTION`: `seed-stage` (supervised test only), `run`, `status`, `reverse`, `early` (negative diagnostic). The script verifies all exact frozen source inputs and recompiles; no public interfaces/peers and never use an existing Kaspa database.

Exact prior `archive-p602-ordinary-replay` capture/source receipt and this package's `STAGED-SHA256.txt` pin the 394 sources. Separate independent storage oracle and fresh actual native restart harness verify every serialized manifest and shard/WAL byte, including incomplete staging, cold recovery, inverse and wrong-scope/corruption refusal. See `VERIFICATION.json` and the linked independent receipt for measured results.

## Reproduction

Use verified Blood 0.0.22, Clang/LLVM19 and the pinned official local protobuf compiler. The optional `--multi-input` accepts the SHA-verified previous multipoint source to avoid repeating its independent full source projection. The optional `--prior-server` accepts the exact previously measured independent producer binary by SHA-256; otherwise rebuild it from its separate original source stage.

```sh
python3 verify_build.py --blood /verified/blood --scratch /scratch/p602-durable-build
unshare --user --map-root-user --net --pid --fork --kill-child=KILL \
  python3 ../archive-p602-durable-oracle/verify_durable.py \
  --outer-namespace "$(readlink /proc/self/ns/net)" \
  --server /scratch/p602-durable-build/server \
  --client /scratch/p602-durable-build/client \
  --inputs /scratch/p602-durable-build/input \
  --prior-scope4-prefix /scratch/previous-scope4-lab-prefix \
  --run-root /scratch/p602-durable-runtime \
  --receipt /scratch/p602-durable-verification.json
```

The prior scope4 lab prefix is an already verified archival test artifact solely for the wrong-scope negative, not a current database. Native harness uses actual isolated local streams in a fresh network/PID namespace and does not replay frozen transport bytes into the client. The independent oracle compares actual observed application frames and all on-disk physical state objects, not only reported roots.

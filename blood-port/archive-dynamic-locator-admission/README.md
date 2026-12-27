# Full bounded archival acquisition after source-bound locator reset

This opt-in stable v11 Custom450 archive integration composes the already verified `archive-dynamic-locator-resume` stage with *the original unchanged* `archive-dynamic-admission` proof and archival history dependencies. It changes only the archive requester entry dispatch to pass the separate local supplement to its existing post-receive validator after closing the connection. No ordinary header receiver rewrite, no altered acquisition logic, no new state acceptance authority, no changes to the primary node or existing storage. This work does not overlap ordinary IBD chunk handling. The prior validated 24-per-chunk archival reader and eight-per-batch body queue remain unchanged.

The independent Python grpcio local fixture peer reconstructs the exact official protobuf requests and responses directly from pinned public Custom450 original corpus (all 321 canonical header identities), compares all 146 original positive wire frames to the previously independently verified source transcript, then serves the actual native Blood requester. Its receiver is not fed future raw header, body or response plans; 119 remotely received payloads and wire envelopes are verified absent from native binary and the two local inputs. The requester validates the exact sealed 211-body prefix and obtains the original locator intersection, 112 header records including four known echoes, 108 previously missing full bodies with 216 transactions in 14 dependency-ready batches. Only after native gRPC closes can the existing admission validator read the independently pinned local row319 nonancestor companion and chronological identity roster. Full historical state validation compares original exact selected steps, block rewards, actual signed transactions, UTXO and sequence commitments, and typed state difference. The local row319 is never counted as remotely retrieved.

The added reset case begins with the actual earlier selected tip313, receives an empty narrowed locator reset, then performs a fresh full locator from correct source320. Actual proof, graph/body pins, roots, output counts and complete typed original state are identical to the original no-reset path. Negative controls include wrong header/body routes after restart, wrong actual body Merkle commitment, and missing or corrupted local companion. The existing archive validation's isolation controls also reject missing and deliberately mutated supplement on each successful full run. Native tests specifically verify no proof report for any failure. `archiveOnly=true`, `trustedPruningAdoption=false`, `currentAdmission=false`, `activeCurrentWrite=false`. No current state or durability write, keys, funds, public peer or current proof, live sync, production daemon admission. The scripted loopback peer supplies independent reconstruction of original public archive data rather than a real historical Kaspa peer or a newly authenticated pruning snapshot.

## Verified native runs

| Case | Requests | Responses | Result |
|---|---:|---:|---|
| Original320 | 26 | 120 | Verified exact historical proof |
| Authentic old tip313 reset to320 | 28 | 122 | Same verified proof |
| Reset wrong header route | 9 | 9 | Refused |
| Reset wrong body route | 15 | 15 | Refused |
| Reset corrupted local supplement | 28 | 122 | Acquired archive data, refused proof |
| Reset missing local supplement | 28 | 122 | Acquired archive data, refused proof |
| Reset valid-route altered body transaction | 15 | 15 | Refused |

All seven actual separate native processes pass, **149 requests and 525 responses** exact, all matched handshake/Pong; no external route in fresh Linux network namespace. Original local prefix SHA256 cd78fbcb5f17bb74fb460153674c20b377ffa57fabe4a9f49be5ef3aa1883ef5e, distinct 11,219B row319 supplement e7a866f950fd06ff284bfe17403958695efb4af3a46b1ebb29b959e3509775ff. Original state 203→422 complete UTXOs, 11 removed/230 added, 40 selected steps, final UTXO root `7524f943ed2312e2395236e0b86ce33a59ba7b225a71650a554f0e2f6ea693c1`, sequence `3e49d1335e17301a0e36d3400a1818b18920f9664f0fe11950a0d7381094067d`, unchanged opaque archive proof identity `fefeac8e31261f343881202a4c9b32727eeae0e5ace363eeab3b6368395a3d04`. Source-only package; no materialized frames, executable, corpus, generated fixture copies or private data.

## Reproduce

Prepare the previous `archive-dynamic-locator-resume` frozen source stage (427 files), exact stable Rusty Kaspa v2.3.0 source commit 2607c4629fe3eddad4e957247c6955358fc96e04 and original public Custom450 corpus. Build with Blood0.0.22, pinned compatible LLVM19/clang, separate scratch path, offline dependency mode. The existing original admission and additional replay sources are copied byte-exact; only unchanged dependency aliases from prior canonical stage are mapped. The exact 25 source pins and 449 staged file checks are enforced.

```sh
python3 "$PKG/stage.py" --repo "$REPO" --locator-stage "$LOCATOR_STAGE" \
  --locator-package "$LOCATOR_PKG" --out "$WORK/stage"
cd "$WORK/stage"
blood --db "$WORK/db" check dynamic-receiver
blood --db "$WORK/db" lint dynamic-receiver
blood --db "$WORK/db" test dynamic-receiver -k 'archive post-receive' --engine vm --timeout 180
blood --db "$WORK/db" test dynamic-receiver -k 'archive post-receive' --engine native --release --timeout 180
blood --db "$WORK/db" build kaspa.archive_dynamic.main --release -o "$WORK/receiver"
OUTER_NETNS="$(readlink /proc/self/ns/net)" unshare --user --map-root-user --net --pid --fork --kill-child=KILL \
  python3 "$PKG/verify_live.py" --repo "$REPO" --upstream "$UPSTREAM" \
  --binary "$WORK/receiver" --run-root "$WORK/live" --protoc "$PROTOC" --grpc-site "$GRPC_SITE"
```

The namespace guard checks fresh independent network namespace, no external interfaces/default routes, sets only loopback available, binds only 127.0.0.1. grpcio1.71.0, protobuf5.29.5, protoc3.21.12. Native check passed, lint only three existing nonblocking graph manual-loop advice, VM1/1 and native1/1 selected archive-post-receive tests. Exact staged source SHA256 is `d9b61872d43d119bbd71146fcd267d7f3e1a71de64e4c10b5e329c0789fb3542`. Native executable SHA256 is recorded as measured, not a promised reproducible digest across independent build paths.

# Full original archive durable address index

A source-only Blood integration that turns the verified full original Custom450 archival proof and real 64-shard durable storage into read-only address balances and ordered UTXO queries. It extends the existing archive-only index implementation rather than introducing a second address database. These are original historical public Devnet fixtures with skipped proof-of-work checks in their test profile: **not current TN10, mainnet, spendable funds or current synchronization authority**.

## Architecture and API

The earlier archive-continuous-pruning-full proof covers the complete original source corpus of 5,001 header/body contexts and 4,680 later accepted-state transitions. Its sealed Proof is required together with reopened native 64-shard state through archive-full-durable-storage, using the already verified immutable KBBIDX64 generation manifest and per-shard WAL objects. The exact proof/source and historical scope are not caller booleans or a claim from a plain JSON receipt.

The new source adapter.blood exposes:

- **open_full(dir, proof, row)**: bind the actual exact retained original proof witness, then reopen the actual active archival manifest and its physical shard state for that root. No stale-root fallback.
- **open_generation(dir, proof, row, generation_digest)**: reopen an explicit immutable retained generation. The digest and original proof root must match. It is distinctly labeled a historical generation, not the active pointer.
- **full_summary(index)**: scoped immutable root/DAA, block ID, accepted sequence, exact row count, raw UTXO total, original state digest, actual generation/revision, and whether the active pointer was checked at open.
- **full_balances(index, addresses)** and **full_page(index, addresses, from, to, limit, token)**: read-only address and UTXO list methods. A prior issued index is an immutable snapshot; use open_full again to check a newly changed active archival generation.
- **request_current(index)**: always refuses. There is no current UTXO profile or live admission in this package.

Opening performs existing native storage verification/replay, including recomputed MuHash, and also recomputes the complete typed accepted-state ordered digest from restored rows. The sealed proof's actual context gives DAA, block ID, root and sequence. The generic address index builder and private view issuer cannot be accessed across packages. Returned summary/page values are diagnostics, not transferable state authority.

The stage reuses the previously verified tn10-wallet-index-rpc/archive-index/index.blood sort, checked sums, canonical key, binary search and page algorithms. Only its provenance-binding entry is replaced. The exact public address/script conversion portion of wallet-readonly-context is reused with Devnet-only scope. No original source package is changed. The 64-shard state remains the persistent source of truth; this secondary query view is rebuilt from it in memory and is not a separate persistent address tree/write engine.

Pages use the original pinned Rusty Kaspa v2.3.0 [script-public-key index](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/indexes/utxoindex/src/stores/script_public_keys.rs) byte ordering, including the little-endian output index and big-endian accepting DAA. Bounds remain 8,192 records, 64 addresses, 256 rows/page, inclusive DAA interval. The exact portable row/root/query-bound cursor is a local read-only continuation format with a SHA-256 checksum, not a signature or transferable network token. Duplicate paginated addresses are refused, balances preserve caller order and duplicates. Absent valid addresses have historical zero rows. This is not the upstream optional-balance wire model. A cursor refuses after the active archival root changes; it is valid again for the identical authenticated root when explicitly reopened or restored. It cannot authorize a write or transfer.

## Verified archive results

Independent Python replay of the original public Go-reference corpus (not fabricated prestate) validates actual predecessor roots and public signature witnesses, then derives full sorted indexes and exact page vectors. Native Blood independently opens the real persisted 64-shard generations and matches them:

| Original row | Header-context DAA | UTXOs | Raw historical sompi |
|---:|---:|---:|---:|
| 4456 | 4451 | 6,273 | 195,667,999,999,996 |
| 4654 | 4653 | 6,476 | 204,599,999,999,997 |
| 4853 | 4852 | 6,675 | 213,355,999,999,997 |
| 5000 | 4996 | 6,820 | 219,735,999,999,998 |

All genuine source records here happen to have one native watch-script bucket. The distinct two-script traversal, cross-bucket cursor ordering and little-endian index behavior are also checked with pure synthetic records in VM/native; those tests do not issue any actual FullIndex authority.

One complete native proof and existing physical durable reorg test was augmented, not emulated. The actual selected sequence is 4456→4654→4853→5000→4853→4654→4456→5000, including forward/reverse branch changes, physical WAL and immutable generation reopens, exact state vectors, stale-plan rejection, and previous-generation retrieval. The new address assertions perform 18 active/retained disk-reopened index checks, 72 exact independent nonempty page fixtures, 18 absent pages, raw complete ordered digest and balance checks, invalid queries, and every changed-root cursor refusal. The same original-root cursor matches again after restoration. Actual pointer/manifest/64 referenced shard hashes are rechecked before and after each read group; no query writes bytes. This is a cold disk reopen with the sealed original proof retained in the same native test process, not a separate-process restart/re-acquisition of the full proof. The previous underlying storage package and its prior genuine durability tests are unchanged.

There is no current indexed state, balance, circulating supply, spending/signing/custody, public RPC submission, or active network. A true current address index and lifecycle must be built only after authenticated current virtual/pruning and UTXO state exists. Full Rust RocksDB parity, production performance, current reorgs and persistent secondary-index writes are not implied by these historical read proofs.

## Reproduce

Use exact Blood 0.0.22, pinned LLVM/Clang/LLD 19 native toolchain, Python 3 and a disk-backed scratch workspace. On a source-only checkout first materialize the exact public Rust upstream corpus and the prior compressed source fixtures:

    python3 blood-port/cli-replay/fetch_public_corpus.py
    python3 blood-port/archive-continuous-pruning-full/materialize.py
    TMPDIR=/path/to/isolated/disk-workspace blood-port/archive-full-address-index/test.sh

The runner verifies the independent public source oracle, stages exact inherited full-proof/storage and index implementations, checks all current Blood source digests (130 native, 126 pure test stage), tests pure VM/native address mechanics and five external privacy probes, then runs the one actual full native archive+storage+address query proof (allow up to 30 minutes). KEEP_WORKSPACE=1 retains isolated test sources. No network connections are made by query/test work. No binaries or large inherited source fixtures are included here; the exact prior source-only materials are pinned and reused.

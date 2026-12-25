# Native ordinary-transaction acceptance on actual Go-origin archive boundaries

Pinned Rusty Kaspa v2.3.0, commit
`2607c4629fe3eddad4e957247c6955358fc96e04`, Blood 0.0.22.
This independent bounded adapter uses the bundled public Go-origin Rust
integration-test corpora, not user/private transaction records. No new
signatures, keys, mining, broadcast, funds or network.

## Historical profile: distinguish original Go provenance from current data

The archived source files have been normalized to the **current pinned
Rust test format** (version-2 headers with sequence roots, version-1
coinbase transactions after the exact version-0 zero-output archived genesis, ordinary version-0). The actual pinned JSON loader
`testing/integration/src/consensus_integration_tests.rs::json_test` loads
`DEVNET_PARAMS.override_params` from the first line; both exact archives
explicitly override Crescendo activation to 0, proof-of-work skipping true,
target time 1000ms, coinbase maturity **200**, storage mass parameter
**10000**, and byte/script/sigop mass prices 1/10/1000. Custom pruning
corpus K=20, Goref1060 K=124. Therefore this is not old pre-Crescendo
consensus execution, not the ordinary TN10 10-BPS 1000-maturity /
1e12-storage-mass profile, and not a real network chain. Pinned `Params`
no longer has a Toccata activation option; the adapter does not invent
such a flag or infer historical network activation from the date. All
actual supported ordinary source transactions have locktime=0, sequence=0,
one canonical native v0 P2PK Schnorr input and no covenant/gas/payload.
No nonexistent PMT is manufactured. The actual absolute locktime predicate
is satisfied by locktime zero; relative lock uses original accepted UTXO
DAA and actual source/accepting POV.

The local module uses fixed exact source-specific archival parameter
selection (not caller-adjustable network rules), actual previous-output
script and witness, P2PK canonical standard script verification through the
pinned previous Blood signature digest and secp verification modules,
custom storage mass and exact value/fee/maturity/sequence/compute/transient
checks. Other script shapes/transaction versions intentionally refuse.

## Actual archive boundaries

| Corpus | Source body row | Source prestate UTXOs | Own ordinary transactions |
|---|---:|---:|---:|
| Goref1060 | 207 | 201 | 2 |
| Goref1060 | 208 | 201 | 2 |
| Custom450 | 212 | 205 | 1 |

The independent generator reproduces each actual source selected-parent
prestate from the archived genesis, walking exact first parents (also
independently checked by ascending work/hash selection over actual prefix
header data) and adding the previous block's actual coinbase outputs with
the **next accepting header's DAA**. Each prior selected path transaction
body is coinbase-only. Every actual header canonical hash, body Merkle
root up to the investigated boundary, every path intermediate original
UTXO commitment, exact source ordinary signature and complete predecessor
row set are independently verified. The prestate is not synthesized from
a previous output with guessed score or guessed amount.

Exact later accepted-past transitions:

| Corpus | Child row | Selected row | Complete actual other merged source rows (in order) | Accepted ordinary | Child's own ordinary |
|---|---:|---:|---|---:|---:|
| Goref1060 | 210 | 208 | 207, 209 | 4 | 4 |
| Custom450 | 214 | 212 | 211 | 1 | 1 |

The independent source roster derives from authenticated archive header
parent topology and strict-past difference (complete archive prefix, work/hash
ordering), not a caller-selected subset. The prior helper agent separately
verified actual GHOSTDAG through these rows. Every ordinary source spend in
these narrow child rosters succeeds; general mergeset rejection/order and
conflict handling beyond them is deliberately not modeled.

Expected actual original child UTXO roots:
- Goref 210, 210 UTXOs: `75aaf7dce408104c4fc5533fa2caed831bda91b6ab98e97adad10629bc64162b`.
  Its own transaction slots 3 and 4 spend actual outputs of earlier
  row207 ordinary transaction, with accepting DAA209 and
  `coinbase=false` (not a fabricated coinbase predecessor).
- Custom 214, 211 UTXOs:
  `147704e523eb3aec34d20df7cb608d7a504bfd6b84287014f905732fa9e9caa8`.
  Source row212 actual prestate root
  `bb50eae8c724445d5dcbab5df505b986d47fbdec9b4339d4e8315dc547e9023a`,
  actual previous output 44e9 at accepting DAA6, source DAA210,
  accepting child DAA212, fee1 sompi, committed storage0.

## API and trust boundary

- `ArchiveBlock{row,header,body}` is exact canonical raw header/hash
  preimage and ordered canonical full transaction hash preimages, not
  protobuf wire. The existing bounded parser/roundtrip and body isolation
  validate exact original Merkle root and ordinary body constraints.
- `bind_source(.Corpus,block,complete_rows)` obtains the exact immutable
  known archive row identity from the generated whitelist, validates
  header and original body, computes the full supplied UTXO multiset root
  and requires its match to the actual public archive header. Build a sealed
  state; absence or change to any row fails. This does not authenticate a
  live chain, nor validate general arbitrary archive identity. Caller rows
  can't choose their own trusted root.
- `replay_path(corpus,original_blocks)` starts from the exact actual
  configured archive genesis with empty UTXO root, accepts only the known
  public first-parent path roster (72 blocks Goref / 70 Custom), reconstructs
  each previous selected coinbase's actual outputs at the accepting header
  DAA, and checks every actual intermediate root. No raw external rows
  supplied; return same sealed source bound.
- `verify_own_input(bound,ordinal)` spends against actual state, source
  header DAA, real original witness, actual custom chain profile, returns
  actual checked digest, amount, score, fee, mass and reversible logical
  diff. `verify_own_all` checks every original noncoinbase body transaction
  against the source's own state; no source body transaction is applied yet.
- `accept_child(selected_bound,other_merged_original_blocks,child_original_block)`
  accepts only the two known archived complete source/child rosters. Verifies
  selected parent's own ordinary scripts at its actual source POV; accepts
  its actual coinbase at child DAA; rechecks every original ordinary
  witness against the evolving current state at accepting POV and applies
  exact immutable UTXO diff. Other merged coinbases are **not** inserted.
  Rebuilds all output rows/UTXO state and requires actual child root.
  Only on success returns sealed `ChildProof` containing resulting
  `child_bound` and exact per-source receipts and aggregate fees/masses.
  Child own ordinary input checks are separate and do not affect its
  already committed accepted-past state.
- Missing input, row, roster, malformed/changed body/header, wrong previous
  root, mismatched typed script/profile and wrong fee/mass or signatures
  refuse; no partial state returned. The proof does not implement full
  historical consensus/DAG qualification, PoW, sequence commitment, subsidy
  reward calculation, PMT/DAA windows, pruning/finality, or persistence.
  Those are separate modules. Tagged known archive rules are not a real
  block-acceptance shortcut.

## Reproduction

`generate_vectors.py --check` independently reconstructs exact full archive
body/header, selected-path rows, roots, checked signature digests, fee/masses
and child transitions from the original archived source bytes. It checks
archive SHA256 and pinned Rust loader/params/context/source digests, uses
std Python BLAKE2b, independent BLAKE3, public affine secp verification and
pure Python MuHash/ChaCha20 (only old function definitions, no writes to
prior generators). `source-receipt.json` records the exact configured
parameters, immutable path/header root sequence, original receipt IDs,
signatures' digest and actual spent records for each source and child.
Original source archive SHA and exact public/native fixture SHA printed by
generator.

`TMPDIR=/disk/path bash test.sh --native` stages clean prior source
dependencies with pinned Blood 0.0.22 and clang19. Native full archive paths and 201/205-row root bindings
are isolated from core VM because the initial real rooted VM run hit the
64MiB byte-work cap (11 refused, 5 gates passed; retained in
`vm-rooted-probe.log`). Eight exact original-script checks in VM use a
single **actual** independently extracted archive record and pinned header/body,
explicitly private diagnostic operation only, not a complete state/acceptance
proof. Native checks the full authenticated roots, paths, and child
transitions. The first native full-path run caught the exact original v0
empty-output genesis distinction; retained `native-first-run.log` and fixed
only row0. Separate probe available. See final verification log.

## Observed final results

Blood check and lint zero findings, **VM 13/13**, **native 26/26**,
zero failed/skipped/refused in final suites. The initial actual complete
state/root VM run is retained as a refusal (11 of 16 exceeded 67,108,864
byte-work cap; 5 passed); those 11 were not counted as VM passes. Native
runs all root-bound checks, exact genesis paths (72 Goref / 70 Custom),
both actual later child-root proofs and all five child-own ordinary
script checks. In Goref child210 the four actual accepted spends (row208
slots1/2, row207 slots1/2) total fee4, storage0, compute8144, transient5056.
Goref source207 inputs originate from selected-path source3 and accepting
DAA4, though the same coinbase ID appears in an archive sibling; the
actual selected-path origin and accepting DAA are retained, not a naive
last dictionary match. Child210 slots3/4 consume real source207 ordinary
outputs with accepting DAA209 and coinbase=false. Custom child214 accepts
source212 slot1 fee1, storage0, compute2036, transient1264. Both original
child UTXO commitments and their own genuine original signatures match.

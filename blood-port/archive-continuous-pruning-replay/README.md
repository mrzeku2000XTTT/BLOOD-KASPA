# Original complete native archival continuity to pruning points402 and602

Blood-native exact original public Custom450 Devnet archive, **skip-PoW**.
Genuinely continuous original accepted-past UTXO state and body/transaction
validation for every original child321..602, seeded only by the previous
sealed full320 replay. This closes the earlier body-state gap at non-genesis
pruning points402 and602 in the retained original corpus. No live network
status, accepted current proof, pruning/retention operation, active database,
mining, signing, keys or funds.

## Pinned source and reuse

Rusty Kaspa2.3.0 commit `2607c4629fe3eddad4e957247c6955358fc96e04`, original
archive `testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz`
SHA256 `b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`.
Original configured Devnet1BPS, K20, P450/F200, merge depth128, DAA
32/min16/sample2, PMT27/sample10, maturity200, storage parameter10000.
Original exact 603 header rows (including genesis) all declare genesis as
header pruning point, first non-gen reference occurs row657 outside this
scope. The larger prior 1200-row pruning authority independently validates
actual points/history for remote archival sink1199. Existing full original
body history below320 is sealed prior `archive-ordinary-replay-later` proof.
Selected predecessor across the new range is either genuine old row316,
whose full state is fetched from that verified proof, or a new native child
already in the current proof. No caller supplied later UTXO row checkpoints.

Standalone copied engine files verified by generator as exactly original
source with only namespace/submodule and row-cap replacements:

- `indexed.blood` and `transactions.blood` from
  `historical-indexed-state-replay/{index,replay}.blood`, namespace
  `kaspa.continuous_transactions`; reused actual B-tree full outpoint state,
  exact original archive context/scripts/signature, own and accepted source
  transaction mass/fee/UTXO/MuHash algorithms. New generated exact immutable
  original row316..602 identity and child321..602 selected parent+ordered
  mergeset source roster (only these supported, no generalized spend rule).
- `coloring.blood` from `ghostdag-bounded-archive/coloring.blood`, distinct
  `kaspa.continuous_ghostdag`, maximum vertices 512→603; exact full
  GHOSTDAG algorithm otherwise unchanged.
- `windows.blood` from `archive-context-windows/windows.blood`, distinct
  namespace and corresponding coloring dependency, complete input bound
  512→603. Actual sampled DAA/PMT cache arithmetic and eviction.
- `context.blood` from `archive-context-windows/archive.blood`, distinct
  namespace and window dependency, exact canonical original prefix max
  320→602. New immutable roster all original602 source IDs. Full context
  independently derives canonical header/body IDs, block graph, exact
  higher parents from measured original proof levels, selected-parent first
  ordering, DAA target and PMT, reward basis and KIP-21 sequence context.
  Existing fixed original skip-PoW proof-level checks remain, original
  header pruning field must be genesis. No PoW acceptance claim.
- `continuous.blood`: actual new combined replay based on checked source/
  reward/sequence helpers from earlier native full320 archive replay;
  modified typed namespaces and explicitly checks source spend mass against
  canonical tx. No prior source files edited; no duplicate full source file
  checked in. `generate.py --check` checks exact copied engine deltas.

Pinned Rust source semantics: `consensus/src/processes/ghostdag`,
`consensus/src/processes/difficulty.rs`, `past_median_time.rs`,
`consensus/src/pipeline/header_processor`,
`consensus/src/pipeline/virtual_processor/utxo_validation.rs` (accepted
source UTXO transition, actual transaction/coinbase reward validation,
sequence), `consensus/seq-commit`, `crypto/muhash`, and
`consensus/src/processes/pruning.rs`, `pruning_proof/apply.rs` (actual point
history and chain segment). No production consensus pruning proof admission
or chain qualification from skip-PoW archival test source.

## Public API

`kaspa.archive_continuous.replay(seed,source602,headers1200)` consumes actual
configured Devnet seed, exact original chronological canonical source
headers/full bodies and existing opaque verified `archive_pruning.Authority`
for full1200 original retained header source. Independently compute actual
603 header contexts (including configured genesis), compare each row ID,
selected parent, blue score/work/DAA, ordered all-blue mergeset, exact original
header pruning point to larger independent archive authority. Run prior
sealed original320 native replay; take real complete actual branch316 state,
cryptographically bind original canonical body/state root through indexed
adapter. For each actual row321..602 selected parent already verified,
reconstruct exact canonical selected and ordered merge body candidates;
verify actual source own transactions, accepted contextual source
transactions, signatures, maturity, storage/compute/transient masses,
fees, candidate own transaction, original child declared accepted-past
MuHash root; compare every accepted source transaction ID/full hash/ordinal
and storage mass to actual public canonical body. Zero declines in original
supported source, any decline fails this scope. Verify complete source reward
values/scripts and exact original KIP-21 active lane/sequence commitment;
never put candidate's own body into its accepted-past UTXO root. Native
exact endpoint full-state re-bind (not incremental only) at rows402 and602;
complete typed state equality checked preimage by preimage.

`frames`, `at`, `context_at`, `state_rows` are read-only clones from private
`Proof`. All new frames321..602 carry source body context/accepted state,
actual root, sequence, ordered source roster, UTXO count, accepted/declined/
own counts, fee and mass totals. Prior materialized state rows through320
come from previously verified proof; no new claim for unavailable earlier
snapshots. `snapshot(proof,headers,402|602)` checks exact same source and
actual pointed history `[0,206,402]` or `[0,206,402,602]` at actual header
source sink1199; derives actual selected-parent threshold roster and calls
existing structural `validate_segment`. Every relevant later segment row is
within body-backed continuous replay and checked context; actual endpoint
native full state complete and typed state digest independently verified.
Private snapshot `summary`/`snapshot_rows` expose actual archived state only;
`request_network_adoption` always refuses. No actual proof activation, DB
write, network status or live current pruning authority.

## Verified actual results

Independent Python full retained actual source replay over **603** rows:
all 603 original MuHash roots, 391 unique original Schnorr witness
verifications, 1,124 accepted source evaluations, zero declines. New native
continuation 282 real children (321–602 inclusive) adds 282 own transactions
and 828 actual accepted-source transaction evaluations, zero declines, sum
of branch-context fee totals 1,179 sompi (not distinct ledger spend total).
Every actual new row's root/sequence/selected parent/ordered merge/fee/mass
and independent context sample/target/PMT/proof digest matches.

| Actual point | Verified complete accepted-past rows | Original UTXO root | Exact canonical typed state digest |
|---:|---:|---|---|
| 402 | 587 | `672fac955e1ac029431f0d954dc9afc2d16b0e1772f965ae567d619b386688fe` | `7529041f06996159547d932fce77ccd36763bc5972ec0ffc1989b8ca68ab1520` |
| 602 | 987 | `f975b3bf10b3768557b7e66fc5a8e3ec04d275346672cdd3e45d5247806d3085` | `ffe22de1d3095d116e1a474a40820446248517f678798ecfe59df3d932e5f081` |

Actual threshold segments 72 and68 rows respectively. The native test checks
both later snapshots positive and actual scope/network refusals. Exact 282
new frame digest `074d31e4a6725001a4f51a5c2f8f90df280e71c3004ecf0826727c83e4514d5d`,
exact context digest `b732ab6d111e926e734ecb1500584136dc3de4835d752e61d982311b83383ffd`.
Native root seed316 417 rows root `534b9bd3abb85e2973f7689b3deb40334140154277e39a0dab776f589a97df5d`.
This is complete native continuity across the specifically supported original
source range, not proof of a generic live node. Later nonzero contextual
storage-mass source641/child645 and actual PP change row657 require expanded
source range and explicit authentic context; not claimed by this package.

Verification: VM1/1 real one-row context including altered header failure,
native2/2 including full actual replay, check and lint0, three intentional
cross-package literals denied (`Proof`, `Snapshot`, same-namespace
`NetworkAdoption`). Seven real context rows exceeded default VM cumulative
64MiB cap; full native run successful, don't misstate VM scalability.
Independent generator --check PASS including source-copy verification.

## Reproducibility and source-only checkout

`generate.py --check` extends only pure independent Python oracle prefix of
previous archive-context generator to exact603 original rows, independently
replays every actual original witness signature and all accepted states
through602 via prior public Python oracle; original actual roots, numeric
window and exact frame/state digests checked. No Blood execution output used
as expected. Expected hashes/roster/receipt reproducible; local raw receipt
about400KB, no excessive duplicate body fixtures.

`run_tests.sh` reuses previous source-only fixture from
`archive-mass-sequence-boundary/fixtures_tests.blood` if present, or calls
`generate.py --check --fixture <temp path>` to reconstruct exact original
canonical source from pinned public archive directly. Independently generated
fallback compared all602 exact header/preimage/body bytes against previous
original fixture successfully. Prior larger 1200-header test fixture uses
its exact deterministic compressed ASCII materializer. No dependency on
raw `archive-context-windows/source-receipt.json` or prior large root-bound
later transaction witness files. Temporary manifests normalize only shared
namespace/header/transaction package identities; verified source unchanged.

Blood0.0.22, Clang/LLD19.1.7 native, offline, workspace-backed TMPDIR:

```sh
python generate.py --check
ENGINE=vm bash run_tests.sh
ENGINE=native bash run_tests.sh
ENGINE=privacy bash run_tests.sh
```
